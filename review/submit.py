"""Submit one reviewer's A6 human review results: commit and push review/submissions/<name>.json.

Usage: python review/submit.py <name>
"""
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from server import ROOT, ReviewStore  # noqa: E402


def git(*args, check=True):
    proc = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)
    if check and proc.returncode:
        raise SystemExit(f"git {' '.join(args)} failed:\n{proc.stderr.strip() or proc.stdout.strip()}")
    return proc


def main():
    store = ReviewStore()
    name = sys.argv[1] if len(sys.argv) > 1 else input(f"Enter your name ({' / '.join(store.names())}): ").strip()
    if name not in store.names():
        raise SystemExit(f"Unknown name: {name}. Choose one of: {', '.join(store.names())}")
    path = store.path(name)
    keys = {t["key"] for t in store.tasks(name)}
    results = store.load(name)["results"]
    missing = sorted(keys - set(results))
    if missing:
        raise SystemExit(f"{len(missing)} claims are not done yet: {', '.join(missing[:8])}{' ...' if len(missing) > 8 else ''}\n"
                         "Finish every claim in the app first (choose Abstain if you are unsure).")
    for key in sorted(keys):
        store.validate(name, {**results[key], "key": key})  # re-check evidence before publishing
    relative = path.relative_to(ROOT).as_posix()
    git("add", relative)
    if git("diff", "--cached", "--quiet", "--", relative, check=False).returncode == 0:
        print("The results file has no new changes; nothing to commit.")
    else:
        counts = {}
        for r in results.values():
            counts[r["label"]] = counts.get(r["label"], 0) + 1
        summary = ", ".join(f"{k} {counts[k]}" for k in ("S", "C", "U", "ABSTAIN") if k in counts)
        git("commit", "-m", f"A6 human review: {name} ({len(keys)} claims; {summary})", "--", relative)
        print("Committed locally.")
    print("Syncing with GitHub...")
    git("pull", "--rebase", "--autostash")
    git("push")
    print(f"Done: {relative} has been pushed to GitHub. Thank you!")


if __name__ == "__main__":
    main()
