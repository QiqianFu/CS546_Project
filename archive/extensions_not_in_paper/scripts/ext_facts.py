"""A6 extension (2026-11-20): FACTS Grounding, 50 short-context examples (seed 546, context <= 600 words).

Two generators x two generation prompts (FACTS native / ours), judged by (a) the project's unchanged
decompose+judge pipeline and (b) DeepMind's published sentence-level prompt, both with gpt-6.1-sol.
Run from the repo root: python scripts/ext_facts.py
"""
import csv, json, random, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from compare.generate import MODELS, call_qwen, call_sol, dashscope_key, codex_command, codex_environment  # noqa: E402
from compare.evaluate import Judge, JUDGE, DECOMPOSITION, JUDGMENTS, check_decomposition, check_judgments  # noqa: E402

OUT = ROOT / "reports" / "a6-extensions-20261120"
WORK = ROOT / "work" / "facts-50"
INPUTS = ROOT / "work" / "ext-inputs"
INPUTS.mkdir(parents=True, exist_ok=True)
for _name in ("examples.csv", "evaluation_prompts.csv"):
    if not (INPUTS / _name).exists():  # CC-BY-4.0, google/FACTS-grounding-public
        import urllib.request
        urllib.request.urlretrieve("https://huggingface.co/datasets/google/FACTS-grounding-public/resolve/main/" + _name, INPUTS / _name)
OUR_SYSTEM = (ROOT / "compare/prompts/generation.txt").read_text(encoding="utf-8")
csv.field_size_limit(10**9)
EXAMPLES = list(csv.DictReader(open(INPUTS / "examples.csv", encoding="utf-8")))
DM_PROMPT = {r["evaluation_method"]: r["evaluation_prompt"]
             for r in csv.DictReader(open(INPUTS / "evaluation_prompts.csv", encoding="utf-8"))}["json"]
N, SEED, MAX_WORDS = 50, 546, 600
DM_SCHEMA = {"type": "object", "additionalProperties": False, "required": ["sentences"], "properties": {
    "sentences": {"type": "array", "items": {"type": "object", "additionalProperties": False,
        "required": ["sentence", "label", "rationale", "excerpt"], "properties": {
            "sentence": {"type": "string"},
            "label": {"type": "string", "enum": ["supported", "unsupported", "contradictory", "no_rad"]},
            "rationale": {"type": "string"}, "excerpt": {"type": ["string", "null"]}}}}}}
DM_WRAPPER = ("Carry out the task described in the user message exactly as written. Do not use tools or browse. "
              "Instead of one JSON object per line, return a single JSON object {\"sentences\": [...]} whose array "
              "holds those objects in order.")


def cached(path, make):
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    value = make()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")
    return value


def dm_judge(row, answer):
    user = (DM_PROMPT.replace("{{user_request}}", row["user_request"])
            .replace("{{context_document}}", row["context_document"]).replace("{{response}}", answer))
    last = None
    for _ in range(3):
        with tempfile.TemporaryDirectory(prefix="facts-dm-") as tmp:
            t = Path(tmp)
            (t / "instructions.txt").write_text(DM_WRAPPER, encoding="utf-8")
            (t / "schema.json").write_text(json.dumps(DM_SCHEMA), encoding="utf-8")
            cmd = codex_command(JUDGE, tmp, t / "answer.json", t / "instructions.txt")
            cmd[-1:-1] = ["--output-schema", str(t / "schema.json")]
            try:
                proc = subprocess.run(cmd, input=user, text=True, encoding="utf-8", capture_output=True,
                                      env=codex_environment(), cwd=tmp, timeout=JUDGE["timeout_seconds"])
                if proc.returncode == 0 and (t / "answer.json").exists():
                    return json.loads((t / "answer.json").read_text(encoding="utf-8"))["sentences"]
                last = f"exit {proc.returncode}: {proc.stderr[-300:]}"
            except Exception as exc:
                last = str(exc)
    raise RuntimeError("DeepMind-prompt judge failed: " + str(last))


def one(job):
    index, row, role, prompt = job
    aid = f"X{index:03d}-{role}-{prompt}"
    res = {"answer_id": aid, "example": index, "role": role, "gen_prompt": prompt,
           "request": row["user_request"], "context_words": len(row["context_document"].split())}
    try:
        if prompt == "native":
            item = {"system": "Follow the instructions given in the user message.", "user": row["full_prompt"]}
        else:
            item = {"system": OUR_SYSTEM, "user": "Source passages:\n\n[1] " + row["context_document"]
                    + "\n\nQuestion: " + row["user_request"]}
        gen = cached(WORK / "answers" / (aid + ".json"), lambda: {"answer": (
            call_qwen(MODELS["weak"], item, KEY) if role == "weak" else call_sol(MODELS["strong"], item))["answer"]})
        answer = gen["answer"]
        res["answer"] = answer
        docs = [{"id": "1", "title": "", "text": row["context_document"]}]
        judge = Judge()
        data = {"answer_id": aid, "question": row["user_request"], "answer": answer}
        atoms = judge.call("decompose", data, DECOMPOSITION, WORK / "stages" / aid / "decompose",
                           lambda v: check_decomposition(v, answer))
        claims = atoms["claims"]
        if claims:
            labels = judge.call("judge", {**data, "claims": claims, "reference_documents": docs}, JUDGMENTS,
                                WORK / "stages" / aid / "judge", lambda v: check_judgments(v, claims, docs))
            by_id = {j["id"]: j for j in labels["judgments"]}
        res["ours"] = [{"text": c["text"], "quote": c["quote"], "label": by_id[c["id"]]["label"],
                        "reason": by_id[c["id"]]["reason"]} for c in claims]
        res["dm"] = cached(WORK / "dm" / (aid + ".json"), lambda: dm_judge(row, answer))
    except Exception as exc:
        res["error"] = str(exc)[:500]
    return res


if __name__ == "__main__":
    KEY = dashscope_key()
    short = [(i, r) for i, r in enumerate(EXAMPLES) if len(r["context_document"].split()) <= MAX_WORDS]
    picked = random.Random(SEED).sample(short, N)
    jobs = [(i, r, role, prompt) for prompt in ("native", "ours") for i, r in picked for role in ("weak", "strong")]
    if len(sys.argv) > 1:
        jobs = jobs[:int(sys.argv[1])]
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(one, jobs))
    (OUT / ("facts50_results.json" if len(sys.argv) == 1 else "facts50_smoke.json")).write_text(
        json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
    print(len(results), "answers;", sum("error" in r for r in results), "errors")
