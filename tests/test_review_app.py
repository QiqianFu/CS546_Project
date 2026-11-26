import json
import shutil
import sys
import tempfile
import threading
import unittest
import urllib.request
from collections import Counter
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "review"))
import server  # noqa: E402


class ReviewAppTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.store = server.ReviewStore(submissions=self.tmp)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def first(self, name):
        return self.store.tasks(name)[0]

    def test_assignment_covers_every_sampled_claim_once(self):
        assigned = [t["key"] for n in self.store.names() for t in self.store.tasks(n)]
        self.assertEqual(len(assigned), 65)
        self.assertEqual(len(set(assigned)), 65)
        self.assertEqual(set(assigned), set(self.store.items))
        sizes = sorted(len(self.store.tasks(n)) for n in self.store.names())
        self.assertLessEqual(sizes[-1] - sizes[0], 1)

    def test_each_reviewer_sees_both_answers_of_their_topics(self):
        for name in self.store.names():
            answers = Counter((t["topic_id"], t["answer_id"]) for t in self.store.tasks(name))
            per_topic = Counter(topic for topic, _ in answers)
            self.assertTrue(all(count == 2 for count in per_topic.values()), name)

    def test_reviewer_materials_never_include_automated_labels_or_identity(self):
        text = json.dumps([self.store.tasks(n) for n in self.store.names()]).lower()
        for term in ("qwen", "gpt-5.6", "model_role", '"label"', "coordinator"):
            self.assertNotIn(term, text)

    def test_judge_only_alce_reference_is_never_served_or_accepted(self):
        for name in self.store.names():
            for task in self.store.tasks(name):
                self.assertEqual([d["id"] for d in task["reference_documents"]], ["1", "2", "3", "4", "5"])
        self.assertNotIn("alce_reference", json.dumps([self.store.tasks(n) for n in self.store.names()]))
        context = json.loads((self.store.review_dir / "human_review_context.json").read_text(encoding="utf-8"))
        reference = context["answers"][0]["reference_documents"][-1]
        self.assertEqual(reference["id"], "alce_reference")
        key = next(t["key"] for n in self.store.names() for t in self.store.tasks(n)
                   if t["answer_id"] == context["answers"][0]["answer_id"])
        owner = self.store.items[key]["reviewer"]
        with self.assertRaisesRegex(ValueError, "passage ID"):
            self.store.save(owner, {"key": key, "label": "S",
                                    "evidence": [{"document_id": "alce_reference", "quote": reference["text"][:30]}]})

    def test_s_requires_exact_quote_from_chosen_document(self):
        task = self.first("Qiqian")
        doc = task["reference_documents"][0]
        with self.assertRaisesRegex(ValueError, "passage ID"):
            self.store.save("Qiqian", {"key": task["key"], "label": "S", "evidence": []})
        with self.assertRaisesRegex(ValueError, "verbatim"):
            self.store.save("Qiqian", {"key": task["key"], "label": "S",
                                       "evidence": [{"document_id": doc["id"], "quote": "not in the document xyz"}]})
        saved = self.store.save("Qiqian", {"key": task["key"], "label": "S",
                                           "evidence": [{"document_id": doc["id"], "quote": doc["text"][:40]}]})
        self.assertEqual(saved["label"], "S")
        data = json.loads(self.store.path("Qiqian").read_text(encoding="utf-8"))
        self.assertEqual(data["results"][task["key"]]["evidence"][0]["document_id"], doc["id"])

    def test_abstain_and_u_need_no_evidence_and_drop_stray_evidence(self):
        task = self.first("Zhe")
        doc = task["reference_documents"][0]
        saved = self.store.save("Zhe", {"key": task["key"], "label": "ABSTAIN",
                                        "evidence": [{"document_id": doc["id"], "quote": doc["text"][:20]}],
                                        "notes": "not sure"})
        self.assertEqual(saved["evidence"], [])
        self.assertEqual(saved["notes"], "not sure")
        self.assertEqual(self.store.save("Zhe", {"key": task["key"], "label": "U"})["label"], "U")

    def test_cannot_save_unknown_label_or_someone_elses_claim(self):
        task = self.first("Chengwei")
        with self.assertRaises(ValueError):
            self.store.save("Chengwei", {"key": task["key"], "label": "maybe"})
        with self.assertRaisesRegex(ValueError, "assignment"):
            self.store.save("Zhe", {"key": task["key"], "label": "U"})

    def test_tolerant_reader_handles_excel_windows_1252_line(self):
        path = self.tmp / "mixed.csv"
        path.write_bytes("a,b\n“utf8”,x\n".encode("utf-8") + b"\x93cp1252\x94,y\n")
        self.assertEqual(server.read_text_tolerant(path).splitlines()[2], "“cp1252”,y")

    def test_disagreements_match_saved_report_and_wait_for_all_reviews(self):
        with self.assertRaisesRegex(ValueError, "reviews are complete"):
            self.store.disagreements()
        completed = server.ReviewStore()
        items = completed.disagreements()
        report = json.loads((server.ROOT / "reports/a6-formal-20261026/human_comparison.json").read_text(encoding="utf-8"))
        self.assertEqual([item["key"] for item in items], report["disagreements"])
        self.assertEqual(len(items), 14)
        self.assertTrue(all(len(item["reference_documents"]) == 5 for item in items))
        self.assertTrue(all(item["automated_label"] != item["human_label"] for item in items))
        for name in completed.names():
            shutil.copy2(completed.path(name), self.store.path(name))
        self.assertEqual(len(self.store.disagreements()), 14)
        with self.store.path("Yuqing").open("a", encoding="utf-8") as stream:
            stream.write("\n")
        with self.assertRaisesRegex(ValueError, "recompute the comparison"):
            self.store.disagreements()

    def test_http_api_saves_and_refuses_cross_origin(self):
        httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.make_handler(self.store))
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{httpd.server_address[1]}"
        try:
            with urllib.request.urlopen(base + "/") as resp:
                page = resp.read().decode("utf-8")
            self.assertIn("A6 hand check", page)
            self.assertIn("View the 14 disagreements", page)
            with urllib.request.urlopen(base + "/disagreements") as resp:
                self.assertIn("14 human-judge disagreements", resp.read().decode("utf-8"))
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                urllib.request.urlopen(base + "/api/disagreements")
            self.assertEqual(ctx.exception.code, 409)
            ctx.exception.close()
            with urllib.request.urlopen(base + "/api/tasks?name=Yuqing") as resp:
                tasks = json.load(resp)["tasks"]
            body = json.dumps({"name": "Yuqing", "key": tasks[0]["key"], "label": "U"}).encode()
            with urllib.request.urlopen(urllib.request.Request(base + "/api/save", body,
                                                               {"Content-Type": "application/json"})) as resp:
                self.assertEqual(json.load(resp)["result"]["label"], "U")
            evil = urllib.request.Request(base + "/api/save", body, {"Content-Type": "application/json",
                                                                       "Origin": "http://evil.example"})
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                urllib.request.urlopen(evil)
            self.assertEqual(ctx.exception.code, 403)
            ctx.exception.close()
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                urllib.request.urlopen(base + "/coordinator_key.json")
            self.assertEqual(ctx.exception.code, 404)
            ctx.exception.close()
        finally:
            httpd.shutdown()
            httpd.server_close()


if __name__ == "__main__":
    unittest.main()
