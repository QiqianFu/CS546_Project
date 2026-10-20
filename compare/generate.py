"""Generate one answer per topic from each model, using the frozen A2 inputs.

  weak:   qwen-flash via the DashScope OpenAI-compatible API (thinking off)
  strong: gpt-5.6-sol via non-interactive `codex exec` (reasoning low, no tools)

Both models receive the same `system` and `user` text from compare/inputs/generation_inputs.json.
Saved outputs are reused on re-run, so an interrupted run resumes without paying twice.
Only call failures are retried (at most MAX_ATTEMPTS); answer quality never triggers a rerun.

Usage:
  python compare/generate.py --run compare/outputs/<name> [--topics ID ...] [--models weak strong]
"""
import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from ragstudy.clients import DISABLED_FEATURES, CallError, inspect_events  # noqa: E402
from ragstudy.common import now, redact  # noqa: E402

INPUTS = ROOT / "compare/inputs/generation_inputs.json"
MAX_ATTEMPTS = 3
MODELS = {
    "weak": {"provider": "dashscope", "model": "qwen-flash",
             "url": "https://maas.qianwenaiapi.com/compatible-mode/v1/chat/completions",
             "params": {"enable_thinking": False, "temperature": 0, "seed": 546, "max_tokens": 400},
             "timeout_seconds": 120},
    "strong": {"provider": "codex", "model": "gpt-5.6-sol", "reasoning_effort": "low",
               "timeout_seconds": 300},
}


def sha256_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def dashscope_key():
    key = os.environ.get("DASHSCOPE_API_KEY", "")
    env = ROOT / ".env"
    if not key and env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            if line.startswith("DASHSCOPE_API_KEY="):
                key = line.partition("=")[2].strip().strip("\"'")
    if not key:
        raise SystemExit("Set DASHSCOPE_API_KEY in the environment or project .env")
    return key


def call_qwen(cfg, item, key):
    body = {"model": cfg["model"], "messages": [{"role": "system", "content": item["system"]},
                                                {"role": "user", "content": item["user"]}], **cfg["params"]}
    request = urllib.request.Request(cfg["url"], data=json.dumps(body).encode(), method="POST",
                                     headers={"Content-Type": "application/json", "Authorization": "Bearer " + key})
    try:
        with urllib.request.urlopen(request, timeout=cfg["timeout_seconds"]) as resp:
            raw = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raise CallError(f"HTTP {exc.code}: {redact(exc.read().decode('utf-8', 'replace'), key)[:500]}")
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise CallError(redact(str(exc), key))
    choice = (raw.get("choices") or [{}])[0]
    text = (choice.get("message") or {}).get("content") or ""
    if not text.strip():
        raise CallError("Empty answer")
    return {"request": body, "response": raw, "answer": text,
            "returned_model": raw.get("model"), "finish_reason": choice.get("finish_reason"),
            "usage": raw.get("usage")}


def codex_command(cfg, directory, output_path, system):
    cmd = ["codex", "exec", "--ignore-user-config", "--strict-config", "--ephemeral",
           "--skip-git-repo-check", "--sandbox", "read-only", "--cd", str(directory),
           "--model", cfg["model"], "--color", "never", "--json", "--output-last-message", str(output_path)]
    settings = {"model_reasoning_effort": cfg["reasoning_effort"], "web_search": "disabled",
                "approval_policy": "never", "project_doc_max_bytes": 0, "mcp_servers": {},
                "features.skip_host_skill_discovery": True, "suppress_unstable_features_warning": True,
                "developer_instructions": system}
    settings.update({"features." + name: False for name in DISABLED_FEATURES})
    for k, v in settings.items():
        cmd.extend(["-c", k + "=" + json.dumps(v)])
    return cmd + ["-"]


def call_sol(cfg, item):
    # Only the Codex login is inherited; API keys in the shell never reach the subprocess.
    allowed = {"PATH", "HOME", "USER", "LOGNAME", "LANG", "LC_ALL", "TMPDIR", "CODEX_HOME"}
    env = {k: v for k, v in os.environ.items() if k in allowed}
    with tempfile.TemporaryDirectory(prefix="compare-gen-") as directory:
        output_path = Path(directory) / "answer.txt"
        command = codex_command(cfg, directory, output_path, item["system"])
        try:
            proc = subprocess.run(command, input=item["user"], text=True, encoding="utf-8", capture_output=True,
                                  env=env, cwd=directory, timeout=cfg["timeout_seconds"])
        except (subprocess.TimeoutExpired, OSError) as exc:
            raise CallError(str(exc))
        log = {"command": command, "exit_code": proc.returncode,
               "events": redact(proc.stdout), "stderr": redact(proc.stderr)[-4000:]}
        if proc.returncode:
            raise CallError(f"codex exit {proc.returncode}: {log['stderr'][-500:]}")
        events = inspect_events(proc.stdout)
        text = output_path.read_text(encoding="utf-8") if output_path.exists() else ""
        if not text.strip():
            raise CallError("Empty answer")
    usage = [e.get("usage") for e in events if e.get("type") == "turn.completed"]
    return {"request": {"model": cfg["model"], "reasoning_effort": cfg["reasoning_effort"],
                        "developer_instructions": item["system"], "stdin": item["user"]},
            "response": log, "answer": text, "returned_model": cfg["model"],
            "finish_reason": "turn.completed", "usage": usage[-1] if usage else None}


def generate(run, topic_ids, model_names):
    items = json.loads(INPUTS.read_text(encoding="utf-8"))
    if topic_ids:
        unknown = set(topic_ids) - {i["topic_id"] for i in items}
        if unknown:
            raise SystemExit(f"Unknown topics: {sorted(unknown)}")
        items = [i for i in items if i["topic_id"] in topic_ids]
    manifest_path = run / "manifest.json"
    manifest = {"inputs_sha256": sha256_file(INPUTS), "script_sha256": sha256_file(__file__),
                "models": {m: MODELS[m] for m in model_names}}
    if manifest_path.exists():
        old = json.loads(manifest_path.read_text(encoding="utf-8"))
        if {k: old[k] for k in manifest} != manifest:
            raise SystemExit("Inputs, script, or model config changed; use a new --run directory")
    else:
        save(manifest_path, {**manifest, "created_at": now()})
    key = dashscope_key() if "weak" in model_names else None
    # Interleave models within each topic so neither model is always run first or last.
    for item in items:
        for name in model_names:
            out = run / "answers" / item["topic_id"] / f"{name}.json"
            if out.exists():
                print(f"skip  {item['topic_id']} / {name} (already saved)")
                continue
            cfg = MODELS[name]
            attempts = []
            for attempt in range(1, MAX_ATTEMPTS + 1):
                started = now()
                try:
                    result = call_qwen(cfg, item, key) if cfg["provider"] == "dashscope" else call_sol(cfg, item)
                except CallError as exc:
                    attempts.append({"attempt": attempt, "started": started, "error": str(exc)[:2000]})
                    save(run / "failures" / item["topic_id"] / f"{name}.json", attempts)
                    print(f"fail  {item['topic_id']} / {name} attempt {attempt}: {str(exc)[:200]}")
                    time.sleep(min(2 ** attempt, 8))
                    continue
                answer = result["answer"].strip()
                save(out, {"topic_id": item["topic_id"], "model_role": name, "model": cfg["model"],
                           "returned_model": result["returned_model"], "started_at": started, "finished_at": now(),
                           "attempt": attempt, "previous_failures": attempts, "finish_reason": result["finish_reason"],
                           "usage": result["usage"], "words": len(answer.split()), "answer": answer,
                           "request": result["request"], "raw_response": result["response"]})
                print(f"ok    {item['topic_id']} / {name}: {len(answer.split())} words, {result['finish_reason']}")
                break
            else:
                print(f"GAVE UP {item['topic_id']} / {name} after {MAX_ATTEMPTS} attempts")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--run", required=True, type=Path)
    parser.add_argument("--topics", nargs="*")
    parser.add_argument("--models", nargs="*", choices=sorted(MODELS), default=["weak", "strong"])
    args = parser.parse_args()
    generate(args.run, args.topics, args.models)


if __name__ == "__main__":
    main()
