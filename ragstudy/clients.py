"""No SDK required for generation; Codex exec is used only as an offline judge."""
import json
import os
import subprocess
import tempfile
import time
from pathlib import Path
from urllib.parse import urlparse

from .common import canonical, digest, load_key, now, prompt, read_json, redact, save_json, validate


class CallError(RuntimeError):
    pass


class DeepSeek:
    def __init__(self, config, key=None):
        self.config = config
        self.key = key or load_key()
        base = config["base_url"].rstrip("/")
        parsed = urlparse(base)
        # Prevent accidentally transmitting the supplied DeepSeek credential elsewhere.
        if parsed.scheme != "https" or parsed.netloc != "api.deepseek.com" or parsed.path not in ("", "/v1"):
            raise ValueError("This client sends credentials only to https://api.deepseek.com[/v1]")
        self.url = base + "/chat/completions"
        if config["model"] == "deepseek-v4-flash" and not config.get("accept_legacy_routing"):
            raise ValueError("Legacy V4 Flash is routed to V4.1; select deepseek-flash explicitly")

    def complete(self, messages, log_dir):
        cfg = self.config
        payload = {"model": cfg["model"], "messages": messages, "temperature": cfg["temperature"],
                   "max_tokens": cfg["max_tokens"], "thinking": {"type": "disabled"},
                   "stream": False, "tool_choice": "none"}
        save_json(Path(log_dir) / "request.json", {"url": self.url, "body": payload})
        for attempt in range(cfg["max_attempts"]):
            # The credential is sent through stdin to curl's config parser, never argv.
            # The request and raw response files contain no Authorization header.
            with tempfile.TemporaryDirectory(prefix="ragstudy-http-") as directory:
                req = Path(directory) / "body.json"
                response_path = Path(directory) / "response.json"
                save_json(req, payload)
                command = ["curl", "--disable", "--silent", "--show-error", "--proto", "=https",
                           "--connect-timeout", "20", "--max-time", str(cfg["timeout_seconds"]),
                           "--request", "POST", "--header", "Content-Type: application/json",
                           "--config", "-", "--data-binary", "@" + str(req),
                           "--output", str(response_path), "--write-out", "%{http_code}", self.url]
                header = 'header = "Authorization: Bearer ' + self.key + '"\n'
                try:
                    proc = subprocess.run(command, input=header, text=True, capture_output=True,
                                          timeout=cfg["timeout_seconds"] + 10)
                except subprocess.TimeoutExpired:
                    proc = None
                raw = response_path.read_text(encoding="utf-8") if response_path.exists() else ""
                status = int(proc.stdout) if proc and proc.stdout.isdigit() else 0
                save_json(Path(log_dir) / f"attempt-{attempt + 1}.json", {
                    "at": now(), "http_status": status, "exit_code": proc.returncode if proc else None,
                    "stderr": redact(proc.stderr, self.key) if proc else "timeout",
                    "response_text": redact(raw, self.key),
                })
                if proc and proc.returncode == 0 and status == 200:
                    try:
                        body = json.loads(raw)
                        choice = body["choices"][0]
                        message = choice["message"]
                        if message.get("tool_calls"):
                            raise CallError("Unexpected tool call; no tool will be executed")
                        if not isinstance(message.get("content"), str):
                            raise CallError("Missing response text")
                        if not body.get("model"):
                            raise CallError("API omitted actual model identity")
                        return {"text": message["content"], "requested_model": cfg["model"],
                                "returned_model": body["model"], "finish_reason": choice.get("finish_reason"),
                                "usage": body.get("usage", {}), "id": body.get("id"), "at": now()}
                    except (ValueError, KeyError, IndexError) as exc:
                        raise CallError("Malformed success response; inspect redacted attempt log") from exc
                retryable = status in (0, 408, 429, 500, 502, 503, 504)
                if not retryable or attempt + 1 == cfg["max_attempts"]:
                    raise CallError(f"DeepSeek request failed (HTTP {status}); see redacted attempt logs")
            time.sleep(min(2 ** attempt, 8))
        raise CallError("DeepSeek exhausted retries")


DISABLED_FEATURES = ["shell_tool", "unified_exec", "apps", "plugins", "hooks", "multi_agent",
                     "browser_use", "browser_use_external", "computer_use", "image_generation",
                     "view_image", "memories", "skill_search", "code_mode", "code_mode_host",
                     "workspace_dependencies", "sleep_tool", "goals"]


def codex_command(config, directory, schema_path, output_path):
    cmd = [config["executable"], "exec", "--ignore-user-config", "--strict-config",
           "--ephemeral", "--skip-git-repo-check", "--sandbox", "read-only",
           "--cd", str(directory), "--model", config["model"], "--color", "never",
           "--json", "--output-schema", str(schema_path), "--output-last-message", str(output_path)]
    settings = {"model_reasoning_effort": config["reasoning_effort"], "web_search": "disabled",
                "approval_policy": "never", "project_doc_max_bytes": 0,
                "mcp_servers": {}, "features.skip_host_skill_discovery": True,
                "suppress_unstable_features_warning": True,
                "developer_instructions": prompt("judge_system")}
    settings.update({"features." + name: False for name in DISABLED_FEATURES})
    for key, value in settings.items():
        cmd.extend(["-c", key + "=" + json.dumps(value)])
    return cmd + ["-"]


def inspect_events(text):
    """Reject tool activity rather than silently accepting a contaminated judgment."""
    events = []
    permitted_items = {"agent_message", "reasoning"}
    turn_started = False
    for line in text.splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        events.append(event)
        if event.get("type") == "turn.started":
            turn_started = True
        item = event.get("item")
        if item and item.get("type") == "error" and not turn_started:
            # This CLI emits these known startup diagnostics as error items even
            # on successful tool-free invocations. They are not model actions.
            message = item.get("message", "")
            if message.startswith(("Under-development features enabled: skip_host_skill_discovery.",
                                   "Code Mode is unavailable because code-mode host is disabled.")):
                continue
        if item and item.get("type") not in permitted_items:
            raise CallError(f"Judge attempted prohibited activity: {item.get('type')}")
        if event.get("type") in ("turn.failed", "error"):
            raise CallError("Codex reported a failed judgment; inspect saved events")
    if not any(x.get("type") == "turn.completed" for x in events):
        raise CallError("Codex did not report turn.completed")
    return events


class CodexJudge:
    def __init__(self, config):
        self.config = config
        allowed = {("gpt-5.6-luna", "medium"), ("gpt-6-astra", "high")}
        if (config["model"], config["reasoning_effort"]) not in allowed:
            raise ValueError("Judge must be gpt-5.6-luna/medium or gpt-6-astra/high")

    def call(self, task, data, schema, log_dir, check=None, reuse_from=None):
        log_dir = Path(log_dir)
        task_prompt = prompt(task) if task != "smoke" else 'Return {"status":"ok"}. No tools.'
        full_prompt = prompt("judge_system") + "\n\n" + task_prompt + "\n\nTASK DATA (JSON):\n" + canonical(data)
        cache_key = digest({"prompt": full_prompt, "schema": schema, "judge": self.config})
        result_path = log_dir / "result.json"
        if result_path.exists():
            cached = read_json(result_path)
            if cached["fingerprint"] != cache_key:
                raise ValueError(f"Judge cache changed: {log_dir}; use a new run directory")
            validate(cached["output"], schema)
            if check:
                check(cached["output"])
            return cached["output"]
        if reuse_from is not None and (Path(reuse_from) / "result.json").exists():
            cached = read_json(Path(reuse_from) / "result.json")
            if cached.get("fingerprint") == cache_key:
                validate(cached["output"], schema)
                if check:
                    check(cached["output"])
                save_json(result_path, {**cached, "reused_from": str(Path(reuse_from).resolve())})
                return cached["output"]
        save_json(log_dir / "input.json", {"prompt": full_prompt, "schema": schema, "judge": self.config})
        previous_error = None
        # Preserve prior attempts across explicit resume invocations. At most the
        # configured number of attempts is permitted for this task fingerprint.
        previous_failures = sorted(log_dir.glob("failure-*.json"))
        completed_attempts = max((int(p.stem.split("-")[-1]) for p in previous_failures), default=0)
        if previous_failures:
            previous_error = read_json(log_dir / f"failure-{completed_attempts}.json")["error"]
        for attempt in range(completed_attempts, self.config["max_attempts"]):
            with tempfile.TemporaryDirectory(prefix="ragstudy-judge-") as directory:
                schema_path, output_path = Path(directory) / "schema.json", Path(directory) / "answer.json"
                save_json(schema_path, schema)
                command = codex_command(self.config, directory, schema_path, output_path)
                # Authenticate with the user's normal Codex login; no DeepSeek/OpenAI API keys
                # or other arbitrary shell secrets are inherited by the judging process.
                allowed_env = {"PATH", "HOME", "USER", "LOGNAME", "LANG", "LC_ALL", "TMPDIR", "CODEX_HOME"}
                if os.name == "nt":
                    # Windows needs these to locate the existing Codex login and
                    # system TLS/network configuration. API credentials stay excluded.
                    allowed_env.update({"USERPROFILE", "APPDATA", "LOCALAPPDATA", "SYSTEMROOT", "SystemRoot",
                                        "WINDIR", "TEMP", "TMP", "HOMEDRIVE", "HOMEPATH"})
                env = {k: v for k, v in os.environ.items() if k in allowed_env}
                text = full_prompt
                if previous_error:
                    text += "\n\nPrevious output failed structural validation: " + previous_error + ". Return corrected JSON."
                try:
                    proc = subprocess.run(command, input=text, text=True, encoding="utf-8", capture_output=True,
                                          env=env, cwd=directory, timeout=self.config["timeout_seconds"])
                    save_json(log_dir / f"attempt-{attempt + 1}.json", {
                        "at": now(), "command": command, "exit_code": proc.returncode,
                        "events": redact(proc.stdout), "stderr": redact(proc.stderr),
                        "output_text": redact(output_path.read_text(encoding="utf-8")) if output_path.exists() else None,
                    })
                    if proc.returncode:
                        raise CallError("Codex exited unsuccessfully; inspect attempt log")
                    events = inspect_events(proc.stdout)
                    result = json.loads(output_path.read_text(encoding="utf-8"))
                    validate(result, schema)
                    if check:
                        check(result)
                    save_json(result_path, {"fingerprint": cache_key, "at": now(), "output": result,
                                           "usage": [x for x in events if x.get("type") == "turn.completed"]})
                    return result
                except (subprocess.TimeoutExpired, OSError, ValueError, CallError) as exc:
                    previous_error = redact(str(exc))[:5000]
                except Exception as exc:
                    # jsonschema's validation errors are also retriable malformed output.
                    from jsonschema.exceptions import ValidationError
                    if not isinstance(exc, ValidationError):
                        raise
                    previous_error = redact(exc.message)[:500]
                save_json(log_dir / f"failure-{attempt + 1}.json", {"at": now(), "error": previous_error})
        raise CallError(f"Judge failed after bounded retries: {log_dir}; {previous_error}")
