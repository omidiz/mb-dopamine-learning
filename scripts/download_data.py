#!/usr/bin/env python3
"""Download all raw data for the project into data/ (or --data-dir).

Every data file used anywhere in the project must be listed in SOURCES so the
data/ folder can be rebuilt from scratch. Only register sources whose URL has
been opened and checked; record the expected SHA-256 after the first verified
download.

On any failure the script stops and prints the host that failed. It never
generates or substitutes synthetic data.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

import requests
from tqdm import tqdm


@dataclass(frozen=True)
class Source:
    name: str            # short identifier
    url: str             # direct download URL (verified)
    filename: str        # path relative to data dir
    sha256: str | None   # expected checksum; None until first verified download
    description: str     # what it is + version / release
    reference: str       # DOI / landing page that documents the file


# No sources registered yet: they are added after reading both preprints and
# opening the data landing pages (see notes/lit_review.md, notes/decisions.md).
SOURCES: list[Source] = []


def sha256sum(path: Path, chunk: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(chunk), b""):
            h.update(block)
    return h.hexdigest()


def download(src: Source, data_dir: Path, force: bool = False) -> Path:
    dest = data_dir / src.filename
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and not force:
        print(f"[skip] {src.name}: {dest} exists")
    else:
        host = urlparse(src.url).netloc
        tmp = dest.with_suffix(dest.suffix + ".part")
        try:
            with requests.get(src.url, stream=True, timeout=60) as r:
                r.raise_for_status()
                total = int(r.headers.get("content-length", 0)) or None
                with tmp.open("wb") as f, tqdm(total=total, unit="B", unit_scale=True, desc=src.name) as bar:
                    for block in r.iter_content(chunk_size=1 << 20):
                        f.write(block)
                        bar.update(len(block))
        except requests.RequestException as exc:
            tmp.unlink(missing_ok=True)
            sys.exit(f"[FAIL] {src.name}: download from host '{host}' failed: {exc}\n"
                     f"Stopping. Do not substitute synthetic data.")
        tmp.replace(dest)
    digest = sha256sum(dest)
    if src.sha256 is not None and digest != src.sha256:
        sys.exit(f"[FAIL] {src.name}: checksum mismatch (got {digest}, expected {src.sha256})")
    if src.sha256 is None:
        print(f"[note] {src.name}: no checksum registered yet; sha256={digest}")
    return dest


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--data-dir", type=Path, default=Path(__file__).resolve().parents[1] / "data")
    p.add_argument("--only", nargs="*", help="names of sources to download (default: all)")
    p.add_argument("--force", action="store_true", help="re-download existing files")
    p.add_argument("--list", action="store_true", help="list registered sources and exit")
    args = p.parse_args()

    if args.list or not SOURCES:
        if not SOURCES:
            print("No data sources registered yet in scripts/download_data.py.")
        for s in SOURCES:
            print(f"{s.name}\t{s.url}\t{s.description}")
        return

    selected = [s for s in SOURCES if not args.only or s.name in args.only]
    args.data_dir.mkdir(parents=True, exist_ok=True)
    manifest = []
    for s in selected:
        path = download(s, args.data_dir, force=args.force)
        manifest.append({"name": s.name, "url": s.url, "file": str(path.relative_to(args.data_dir)),
                         "sha256": sha256sum(path), "reference": s.reference})
    stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    (args.data_dir / "MANIFEST.json").write_text(json.dumps({"downloaded_utc": stamp, "files": manifest}, indent=2))
    print(f"Wrote {args.data_dir / 'MANIFEST.json'}")


if __name__ == "__main__":
    main()
