#!/usr/bin/env python3
"""Download and cache official candidate documents."""

from __future__ import annotations

import argparse
import csv
import hashlib
import os
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Lock
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen


USER_AGENT = (
    "TSIAV academic dataset pilot/0.1 "
    "(ORCID 0009-0003-7141-0891)"
)


def local_name(url: str) -> str:
    name = Path(urlparse(url).path).name
    if name:
        return name
    return hashlib.sha256(url.encode("utf-8")).hexdigest() + ".htm"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=Path("data/interim/candidates.csv"))
    parser.add_argument("--output", type=Path, default=Path("data/raw/docs"))
    parser.add_argument(
        "--failures",
        type=Path,
        default=Path("data/interim/download_failures.csv"),
    )
    parser.add_argument("--delay", type=float, default=2.3)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--cache", type=Path, action="append", default=[],
                        help="Reuse documents already in this directory. Repeat for multiple caches.")
    args = parser.parse_args()
    if args.workers < 1 or args.delay < 0:
        parser.error("--workers must be positive and --delay must be nonnegative.")

    args.output.mkdir(parents=True, exist_ok=True)
    with args.input.open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))

    destinations: dict[str, str] = {}
    for row in rows:
        url = row["source_url"]
        name = local_name(url)
        if destinations.setdefault(name, url) != url:
            raise ValueError(f"Different URLs share the cache filename {name}.")
    rows = list({row["source_url"]: row for row in rows}.values())

    request_lock = Lock()
    last_request = 0.0

    def download(row: dict[str, str]) -> tuple[str, dict[str, str] | None]:
        nonlocal last_request
        url = row["source_url"]
        name = local_name(url)
        destination = args.output / name
        for folder in [args.output, *args.cache]:
            existing = folder / name
            if existing.is_file() and existing.stat().st_size > 0:
                return "cached", None
        error: Exception | None = None
        for attempt in range(1, 4):
            temporary = None
            try:
                request = Request(url, headers={"User-Agent": USER_AGENT})
                with request_lock:
                    delay = last_request + args.delay - time.monotonic()
                    if delay > 0:
                        time.sleep(delay)
                    last_request = time.monotonic()
                with urlopen(request, timeout=45) as response:
                    payload = response.read()
                if not payload:
                    raise OSError("Server returned an empty document")
                if destination.suffix.lower() == ".pdf" and not payload.startswith(b"%PDF-"):
                    raise OSError("Server returned a non-PDF response for a PDF URL")
                with tempfile.NamedTemporaryFile(dir=args.output, delete=False) as handle:
                    temporary = Path(handle.name)
                    handle.write(payload)
                os.replace(temporary, destination)
                return "downloaded", None
            except (HTTPError, URLError, TimeoutError, OSError) as exc:
                error = exc
                if isinstance(exc, HTTPError) and exc.code in {404, 410}:
                    break
                if attempt < 3:
                    time.sleep(args.delay * (2**attempt))
            finally:
                if temporary is not None:
                    temporary.unlink(missing_ok=True)
        return "failed", {
            "rg_date": row.get("rg_date", ""), "title_tr": row.get("title_tr", ""),
            "source_url": url, "local_file": str(destination), "error": repr(error),
        }

    downloaded = 0
    cached = 0
    failures: list[dict[str, str]] = []
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        for position, (status, failure) in enumerate(pool.map(download, rows), start=1):
            downloaded += status == "downloaded"
            cached += status == "cached"
            if failure is not None:
                failures.append(failure)
            if position % 20 == 0:
                print(
                    f"Progress {position}/{len(rows)}: downloaded={downloaded}, "
                    f"cached={cached}, failures={len(failures)}",
                    flush=True,
                )

    args.failures.parent.mkdir(parents=True, exist_ok=True)
    failure_fields = ["rg_date", "title_tr", "source_url", "local_file", "error"]
    with args.failures.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=failure_fields)
        writer.writeheader()
        writer.writerows(failures)

    print(
        f"Done: downloaded={downloaded}, cached={cached}, "
        f"failures={len(failures)}; failure log={args.failures}"
    )


if __name__ == "__main__":
    main()
