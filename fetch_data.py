"""Downloads the three public datasets from Hugging Face into ./data and checks them against the versions our
published numbers were measured on (sha256). A changed file still works, but the task sample may differ."""

import hashlib
import sys
import urllib.request
from pathlib import Path

HF = "https://huggingface.co/datasets"
FILES = {
    "mmlu_pro.parquet": (f"{HF}/TIGER-Lab/MMLU-Pro/resolve/main/data/test-00000-of-00001.parquet",
                         "0e24a191921c2f453518a537a8b2117bd137e7714d4ef1565e9ba06c1ecb9ad8"),
    "aime2025.parquet": (f"{HF}/MathArena/aime_2025/resolve/main/data/train-00000-of-00001.parquet",
                         "9f9066ff48ad2e31f9bf1b1ac6d5e80693195f987985f2859f89dd25ffa51c2d"),
    "lcb_test6.jsonl": (f"{HF}/livecodebench/code_generation_lite/resolve/main/test6.jsonl",
                        "bb4c364f71921c4495a6ad15abe1a927350b720009f4933e2e71f8af0f6fd1f5"),
}


def main(target=Path("data")):
    target.mkdir(exist_ok=True)
    changed = False
    for name, (url, sha) in FILES.items():
        path = target / name
        if not path.exists():
            print(f"loading {name} …", flush=True)
            tmp = path.with_suffix(".part")
            urllib.request.urlretrieve(url, tmp)
            tmp.rename(path)
        ok = hashlib.sha256(path.read_bytes()).hexdigest() == sha
        changed |= not ok
        print(f"{name}: {'ok' if ok else 'DIFFERENT from the measured version'}")
    if changed:
        print("Warning: results are not directly comparable with the published numbers.", file=sys.stderr)


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else Path("data"))
