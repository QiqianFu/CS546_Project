"""Download official data only; this is preparation, never model-time browsing."""
import argparse
import hashlib
import json
import tarfile
from pathlib import Path
from urllib.request import urlopen

SOURCES = {
    "halueval": ("https://raw.githubusercontent.com/RUCAIBox/HaluEval/main/data/dialogue_data.json", "halueval_dialogue.json"),
    "diahalu": ("https://raw.githubusercontent.com/141forever/DiaHalu/main/DiaHalu_Bench.jsonl", "diahalu.jsonl"),
    "alce": ("https://huggingface.co/datasets/princeton-nlp/ALCE-data/resolve/main/ALCE-data.tar", "ALCE-data.tar"),
}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("dataset", choices=SOURCES)
    parser.add_argument("--out", default="data/raw")
    args = parser.parse_args()
    url, filename = SOURCES[args.dataset]
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    path = out / filename
    if not path.exists():
        temporary = path.with_suffix(path.suffix + ".partial")
        print(f"Downloading {args.dataset}; ALCE archive is about 451 MB.", flush=True)
        with urlopen(url, timeout=120) as response, temporary.open("wb") as f:
            while block := response.read(1024 * 1024):
                f.write(block)
        temporary.replace(path)
    checksum = hashlib.file_digest(path.open("rb"), "sha256").hexdigest() if hasattr(hashlib, "file_digest") else hashlib.sha256(path.read_bytes()).hexdigest()
    (out / (filename + ".source.json")).write_text(json.dumps({"url": url, "sha256": checksum}, indent=2))
    if args.dataset == "alce":
        # Never extract archive paths or links. Copy only regular ELI5 JSON files
        # into flattened names under the explicitly chosen output directory.
        with tarfile.open(path) as archive:
            for member in archive:
                if member.isfile() and "eli5" in member.name.lower() and member.name.endswith(".json"):
                    target = out / Path(member.name).name
                    with archive.extractfile(member) as src, target.open("wb") as dst:
                        while block := src.read(1024 * 1024):
                            dst.write(block)
                    print(target)
    else:
        print(path)


if __name__ == "__main__":
    main()
