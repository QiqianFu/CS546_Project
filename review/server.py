"""Local web app for the A6 blind human spot check.

Start it with review/start_review.command (macOS), review/start_review.sh, or
review/start_review.bat (Windows). The original review API serves only the 65
sampled claims, anonymous answers, and their reference documents. After all four
reviews are complete, a separate read-only page shows saved human/automatic
disagreements. Each reviewer's work is saved after every click to
review/submissions/<name>.json; submit it with review/submit.py.

Only the Python standard library is used, and the server listens on 127.0.0.1 only.
"""
import argparse
import csv
import hashlib
import io
import json
import os
import socket
import sys
import tempfile
import threading
import webbrowser
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parent.parent
REVIEW_DIR = ROOT / "arena/reviews/a6-formal-20261026-v1"
COMPARISON = ROOT / "reports/a6-formal-20261026/human_comparison.csv"
TOPICS = ROOT / "compare/inputs/topics.json"
APP_DIR = Path(__file__).resolve().parent
ASSIGNMENTS = APP_DIR / "assignments.json"
SUBMISSIONS = APP_DIR / "submissions"
LABELS = {"S", "C", "U", "ABSTAIN"}
# Human reviewers judge only against what the generators saw (passages 1-5); the judge-only
# ALCE reference is never served. See archive/arena/DECISIONS.md, 2026-10-26.
HIDDEN_DOCUMENTS = {"alce_reference"}


def read_text_tolerant(path):
    """Decode UTF-8, falling back per line to Windows-1252 (an Excel save of a UTF-8 CSV)."""
    lines = []
    for raw in Path(path).read_bytes().split(b"\n"):
        try:
            lines.append(raw.decode("utf-8-sig" if not lines else "utf-8"))
        except UnicodeDecodeError:
            lines.append(raw.decode("cp1252"))
    return "\n".join(lines)


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def sha256_text(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


class ReviewStore:
    def __init__(self, review_dir=REVIEW_DIR, topics=TOPICS, assignments=ASSIGNMENTS, submissions=SUBMISSIONS):
        self.review_dir, self.submissions = Path(review_dir), Path(submissions)
        self.lock = threading.Lock()
        rows = list(csv.DictReader(io.StringIO(read_text_tolerant(self.review_dir / "human_review.csv"))))
        context = json.loads((self.review_dir / "human_review_context.json").read_text(encoding="utf-8"))
        answers = {a["answer_id"]: a for a in context["answers"]}
        topic_by_question = {t["question"]: t["id"] for t in json.loads(Path(topics).read_text(encoding="utf-8"))}
        self.assignment = json.loads(Path(assignments).read_text(encoding="utf-8"))
        owner = {topic: name for name, topic_ids in self.assignment["reviewers"].items() for topic in topic_ids}
        self.items = {}
        for row in rows:
            answer = answers[row["answer_id"]]
            topic_id = topic_by_question[answer["question"]]
            key = f"{row['answer_id']}/{row['claim_id']}"
            self.items[key] = {"key": key, "answer_id": row["answer_id"], "claim_id": row["claim_id"],
                               "topic_id": topic_id, "reviewer": owner[topic_id], "claim": row["claim"],
                               "original_quote": row["original_quote"], "question": answer["question"],
                               "answer": answer["answer"],
                               "reference_documents": [d for d in answer["reference_documents"]
                                                       if d["id"] not in HIDDEN_DOCUMENTS]}
        self.assignment_sha256 = sha256_text(json.dumps(self.assignment, sort_keys=True, ensure_ascii=False))

    def names(self):
        return list(self.assignment["reviewers"])

    def tasks(self, name):
        if name not in self.assignment["reviewers"]:
            raise KeyError("Unknown reviewer")
        order = {t: i for i, t in enumerate(self.assignment["reviewers"][name])}
        mine = [i for i in self.items.values() if i["reviewer"] == name]
        return sorted(mine, key=lambda i: (order[i["topic_id"]], i["answer_id"], int(i["claim_id"][1:])))

    def path(self, name):
        return self.submissions / f"{name}.json"

    def load(self, name):
        path = self.path(name)
        if path.exists():
            return json.loads(path.read_text(encoding="utf-8"))
        return {"reviewer": name, "review_set": self.review_dir.name,
                "assignment_sha256": self.assignment_sha256, "results": {}}

    def summary(self):
        out = []
        for name in self.names():
            keys = {i["key"] for i in self.tasks(name)}
            done = sum(k in keys for k in self.load(name)["results"])
            out.append({"name": name, "total": len(keys), "done": done,
                        "topics": self.assignment["reviewers"][name]})
        return out

    def disagreements(self):
        """Show saved A6 disagreements only after all independent reviews are complete."""
        if any(row["done"] != row["total"] for row in self.summary()):
            raise ValueError("Not all four reviews are complete yet, so automatic labels stay hidden.")
        comparison = json.loads(COMPARISON.with_suffix(".json").read_text(encoding="utf-8"))
        for name, expected in comparison["sources"]["submissions_sha256"].items():
            actual = hashlib.sha256(self.path(name).read_bytes()).hexdigest()
            if actual != expected:
                raise ValueError("The human submissions do not match the saved human-judge comparison; recompute the comparison first.")
        with COMPARISON.open(encoding="utf-8", newline="") as stream:
            rows = list(csv.DictReader(stream))
        if len(rows) != len(self.items) or {f"{r['answer_id']}/{r['claim_id']}" for r in rows} != set(self.items):
            raise ValueError("The comparison file does not match the current review sample.")
        out = []
        for row in rows:
            if row["reference_only"] == "True" or row["human_label"] == "ABSTAIN":
                continue
            if row["automated_label"] == row["human_label"]:
                continue
            item = self.items[f"{row['answer_id']}/{row['claim_id']}"]
            if row["reviewer"] != item["reviewer"] or row["topic_id"] != item["topic_id"] or row["claim"] != item["claim"]:
                raise ValueError("The comparison file does not match the current review materials.")
            out.append({
                **item,
                "model_role": row["model_role"], "reviewer": row["reviewer"],
                "automated_label": row["automated_label"], "human_label": row["human_label"],
                "automated_reason": row["automated_reason"],
                "automated_evidence": json.loads(row["automated_evidence"]),
                "human_evidence": json.loads(row["human_evidence"]),
            })
        return out

    def validate(self, name, payload):
        key = payload.get("key", "")
        item = self.items.get(key)
        if item is None or item["reviewer"] != name:
            raise ValueError("This claim is not in your assignment list")
        label = payload.get("label")
        if label not in LABELS:
            raise ValueError("The label must be S, C, U, or ABSTAIN")
        evidence = []
        for ev in payload.get("evidence") or []:
            doc_id, quote = str(ev.get("document_id", "")).strip(), ev.get("quote", "").strip()
            if not doc_id and not quote:
                continue
            docs = {d["id"]: d for d in item["reference_documents"]}
            if doc_id not in docs:
                raise ValueError("Choose a passage ID")
            if not quote or not (quote in docs[doc_id]["text"] or quote in docs[doc_id].get("title", "")):
                raise ValueError(f"The evidence quote must be copied verbatim from passage {doc_id}")
            evidence.append({"document_id": doc_id, "quote": quote})
        if label in {"S", "C"} and not evidence:
            raise ValueError("S and C labels need a passage ID and an evidence quote")
        return {"answer_id": item["answer_id"], "claim_id": item["claim_id"], "label": label,
                "evidence": evidence if label in {"S", "C"} else [],
                "split_issue": (payload.get("split_issue") or "").strip(),
                "notes": (payload.get("notes") or "").strip(), "saved_at": now()}

    def save(self, name, payload):
        result = self.validate(name, payload)
        with self.lock:
            data = self.load(name)
            if data.get("assignment_sha256") != self.assignment_sha256:
                raise ValueError("The assignment has changed; contact the coordinator")
            data["results"][payload["key"]] = result
            data["updated_at"] = result["saved_at"]
            self.submissions.mkdir(parents=True, exist_ok=True)
            fd, tmp = tempfile.mkstemp(dir=self.submissions, suffix=".tmp")
            with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
                json.dump(data, f, ensure_ascii=False, indent=2, sort_keys=True)
                f.write("\n")
            os.replace(tmp, self.path(name))
        return result


def make_handler(store):
    page = (APP_DIR / "index.html").read_bytes()
    comparison_page = (APP_DIR / "disagreements.html").read_bytes()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            pass

        def send(self, status, body, ctype="application/json; charset=utf-8"):
            data = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            url = urlparse(self.path)
            try:
                if url.path in ("/", "/index.html"):
                    return self.send(200, page, "text/html; charset=utf-8")
                if url.path == "/disagreements":
                    return self.send(200, comparison_page, "text/html; charset=utf-8")
                if url.path == "/api/disagreements":
                    return self.send(200, {"items": store.disagreements()})
                if url.path == "/api/reviewers":
                    return self.send(200, {"reviewers": store.summary(), "platform": sys.platform})
                if url.path == "/api/tasks":
                    name = parse_qs(url.query).get("name", [""])[0]
                    return self.send(200, {"tasks": store.tasks(name), "results": store.load(name)["results"]})
            except KeyError as exc:
                return self.send(404, {"error": str(exc)})
            except ValueError as exc:
                return self.send(409, {"error": str(exc)})
            self.send(404, {"error": "Not found"})

        def do_POST(self):
            if urlparse(self.path).path != "/api/save":
                return self.send(404, {"error": "Not found"})
            if self.headers.get("Origin") not in (None, f"http://{self.headers.get('Host')}"):
                return self.send(403, {"error": "Cross-origin request refused"})
            try:
                payload = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))).decode("utf-8"))
                result = store.save(payload.get("name", ""), payload)
            except (ValueError, KeyError, json.JSONDecodeError) as exc:
                return self.send(400, {"error": str(exc)})
            self.send(200, {"result": result})

    return Handler


def free_port(start=8546):
    for port in range(start, start + 20):
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", port)) != 0:
                return port
    raise SystemExit("No free local port between 8546 and 8565")


def main():
    parser = argparse.ArgumentParser(description="A6 human review app")
    parser.add_argument("--port", type=int)
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--submissions", type=Path, default=SUBMISSIONS, help=argparse.SUPPRESS)  # for testing
    args = parser.parse_args()
    store = ReviewStore(submissions=args.submissions)
    port = args.port or free_port()
    server = ThreadingHTTPServer(("127.0.0.1", port), make_handler(store))
    url = f"http://127.0.0.1:{port}/"
    print(f"A6 hand-check app is running at {url}")
    print(f"Each save writes your results to {args.submissions}/<your name>.json")
    print("Close this window or press Ctrl+C to quit.")
    if not args.no_browser:
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
