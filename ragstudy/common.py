import hashlib
import json
import os
import re
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parent.parent
CONDITIONS = ("no_retrieval", "relevant_rag", "citation_rag", "noisy_rag")


def now():
    return datetime.now(timezone.utc).isoformat()


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def save_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".write-", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(value, f, ensure_ascii=False, indent=2)
            f.write("\n")
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def load_key(root=ROOT):
    key = os.environ.get("DEEPSEEK_API_KEY", "")
    env = Path(root) / ".env"
    if not key and env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            if line.startswith("DEEPSEEK_API_KEY="):
                key = line.partition("=")[2].strip().strip("\"'")
    if not key or key == "replace_with_your_key":
        raise ValueError("Set DEEPSEEK_API_KEY in the environment or project .env")
    if any(x in key for x in ['\n', '\r', '"', '\\']):
        raise ValueError("Invalid API key format")
    return key


def redact(text, secret=None):
    if secret:
        text = text.replace(secret, "[REDACTED]")
    return re.sub(r"\bsk-[A-Za-z0-9_-]+", "[REDACTED]", text)


def validate(value, schema):
    Draft202012Validator(schema).validate(value)


def identifier(text):
    if not re.fullmatch(r"[A-Za-z0-9_-]+", text):
        raise ValueError(f"Unsafe identifier: {text!r}")
    return text


def prompt(name):
    return (Path(__file__).parent / "prompts" / (name + ".txt")).read_text(encoding="utf-8")


def protocol_digest():
    # Changes to implementation or prompts cannot silently mix with a resumed run.
    root = Path(__file__).parent
    files = sorted(root.rglob("*.py")) + sorted((root / "prompts").glob("*.txt"))
    return digest({str(p.relative_to(root)): p.read_text(encoding="utf-8") for p in files})


def ratio(numerator, denominator):
    return numerator / denominator if denominator else None
