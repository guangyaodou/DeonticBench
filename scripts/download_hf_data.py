#!/usr/bin/env python3
"""Download DeonticBench data from HuggingFace and write it to data/.

This populates the same data/<domain>/<split>.json layout that the
experimental scripts (experiments/run_*.sh) expect, so you can use a
fresh HuggingFace checkout instead of relying on the files bundled in
the repository.

Usage
-----
# Download all domains and splits (default)
python scripts/download_hf_data.py

# Download specific domains
python scripts/download_hf_data.py --domains sara_numeric airline

# Download specific splits only
python scripts/download_hf_data.py --splits smoke hard

# Custom output directory
python scripts/download_hf_data.py --output-dir /path/to/data

# A previous dataset version (Hugging Face revision / tag), overwriting local files
python scripts/download_hf_data.py --revision v1.0 --force

Note: The pipeline reads the shared statutes of sara_numeric, sara_binary,
and airline from the statute files in statutes/, which ship with the
repository. The Hugging Face records also carry this text in their
`statutes` field.
"""
import argparse
import json
import re
import sys
from pathlib import Path
from typing import List, Optional

REPO_ROOT = Path(__file__).resolve().parent.parent

HF_REPO = "gydou/DeonticBench"

# Map local domain names → HuggingFace dataset config names and output dirs.
DOMAIN_CONFIG = {
    "sara_numeric": {"hf_config": "sara_numeric", "out_dir": "sara_numeric"},
    "sara_binary":  {"hf_config": "sara_binary",  "out_dir": "sara_binary"},
    "airline":      {"hf_config": "airline",       "out_dir": "airline"},
    "housing":      {"hf_config": "housing",       "out_dir": "housing"},
    "uscis":        {"hf_config": "uscis-aao",     "out_dir": "uscis-aao"},
}

ALL_DOMAINS = list(DOMAIN_CONFIG.keys())
# "smoke" is not a separate split on HuggingFace — it is derived from the
# first 5 cases of "hard" and written automatically when "hard" is downloaded.
ALL_SPLITS  = ["smoke", "hard", "whole"]


def strip_prolog_fences(s: str) -> str:
    """Remove ```prolog ... ``` markdown fences from a reference_prolog string."""
    if not s or not s.lstrip().startswith("```"):
        return s
    s = re.sub(r"^```(?:prolog)?\s*\n?", "", s.lstrip(), flags=re.IGNORECASE)
    s = re.sub(r"\n?```\s*$", "", s.rstrip(), flags=re.IGNORECASE)
    return s.strip()


def download_split(hf_config: str, split: str, cache_dir: Optional[Path] = None,
                   revision: Optional[str] = None) -> List[dict]:
    """Load one (config, split) pair from HuggingFace and return a plain list."""
    from datasets import load_dataset  # imported here so the error is clear

    ds = load_dataset(
        HF_REPO, hf_config, split=split, trust_remote_code=False,
        cache_dir=str(cache_dir) if cache_dir else None, revision=revision,
    )
    rows = [dict(row) for row in ds]
    for row in rows:
        if "reference_prolog" in row and isinstance(row["reference_prolog"], str):
            row["reference_prolog"] = strip_prolog_fences(row["reference_prolog"])
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Download DeonticBench from HuggingFace into data/",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "--domains",
        nargs="+",
        choices=ALL_DOMAINS,
        default=ALL_DOMAINS,
        metavar="DOMAIN",
        help=f"Domains to download (default: all). Choices: {', '.join(ALL_DOMAINS)}",
    )
    parser.add_argument(
        "--splits",
        nargs="+",
        choices=ALL_SPLITS,
        default=ALL_SPLITS,
        metavar="SPLIT",
        help=f"Splits to download (default: all). Choices: {', '.join(ALL_SPLITS)}",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=REPO_ROOT / "data",
        help="Root output directory (default: <repo>/data)",
    )
    parser.add_argument(
        "--revision",
        default=None,
        help="Hugging Face dataset revision (tag, branch, or commit), e.g. v1.0 "
             "(default: main, the current release)",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Overwrite existing files (default: skip if already present)",
    )
    parser.add_argument(
        "--cache-dir",
        type=Path,
        default=REPO_ROOT / ".hf_cache",
        help="HuggingFace datasets cache directory (default: <repo>/.hf_cache)",
    )
    args = parser.parse_args()

    try:
        import datasets as _ds  # noqa: F401
    except ImportError:
        print(
            "ERROR: 'datasets' package not found.\n"
            "Install it with:  pip install datasets",
            file=sys.stderr,
        )
        sys.exit(1)

    for domain in args.domains:
        cfg = DOMAIN_CONFIG[domain]
        hf_config = cfg["hf_config"]
        out_dir = args.output_dir / cfg["out_dir"]
        out_dir.mkdir(parents=True, exist_ok=True)

        hard_rows: Optional[List[dict]] = None

        for split in args.splits:
            out_path = out_dir / f"{split}.json"

            if out_path.exists() and not args.force:
                print(f"  [skip] {out_path} already exists (use --force to overwrite)")
                continue

            # smoke is derived from the first 5 cases of hard — not on HF.
            if split == "smoke":
                if hard_rows is None:
                    hard_path = out_dir / "hard.json"
                    if hard_path.exists():
                        with open(hard_path, encoding="utf-8") as f:
                            hard_rows = json.load(f)
                    else:
                        print(f"Downloading {domain}/hard (needed for smoke) …", end=" ", flush=True)
                        try:
                            hard_rows = download_split(hf_config, "hard", args.cache_dir, args.revision)
                        except Exception as exc:
                            print(f"FAILED\n  {exc}", file=sys.stderr)
                            hard_rows = []
                        if hard_rows:
                            with open(hard_path, "w", encoding="utf-8") as f:
                                json.dump(hard_rows, f, ensure_ascii=False, indent=2)
                            print(f"done  ({len(hard_rows)} cases → {hard_path})")

                rows = hard_rows[:5]
                with open(out_path, "w", encoding="utf-8") as f:
                    json.dump(rows, f, ensure_ascii=False, indent=2)
                print(f"Generating {domain}/smoke … done  ({len(rows)} cases → {out_path})")
                continue

            print(f"Downloading {domain}/{split} …", end=" ", flush=True)
            try:
                rows = download_split(hf_config, split, args.cache_dir, args.revision)
            except Exception as exc:
                print(f"FAILED\n  {exc}", file=sys.stderr)
                continue

            if split == "hard":
                hard_rows = rows

            with open(out_path, "w", encoding="utf-8") as f:
                json.dump(rows, f, ensure_ascii=False, indent=2)

            print(f"done  ({len(rows)} cases → {out_path})")

    print("\nAll done.")
    print(
        "\nNote: the pipeline reads the SARA and Airline statutes from statutes/sara and\n"
        "statutes/airline, which are bundled with the repository."
    )


if __name__ == "__main__":
    main()
