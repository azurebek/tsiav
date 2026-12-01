"""Trace supplementary Gazette indexes linked from the cache and recover available gaps."""

from __future__ import annotations

import argparse
import csv
import re
import sqlite3
import time
from collections import defaultdict
from contextlib import closing
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from build_index_inventory import FIRST_DAY, ROOT, SNAPSHOT, IndexLinks


SUPPLEMENT = re.compile(r"(\d{8})(M\d+)\.htm", re.IGNORECASE)
ARCHIVE_HOSTS = {"www.resmigazete.gov.tr", "resmigazete.gov.tr", "rega.basbakanlik.gov.tr"}


def archive_url(filename: str) -> str:
    return f"https://www.resmigazete.gov.tr/eskiler/{filename[:4]}/{filename[4:6]}/{filename}"


def find_gaps(inventory: Path) -> dict[str, set[str]]:
    with closing(sqlite3.connect(inventory.resolve().as_uri() + "?mode=ro", uri=True)) as conn:
        cached = {name.lower() for (name,) in conn.execute("SELECT index_file FROM issues")}
        gaps = defaultdict(set)
        for index_file, url in conn.execute("SELECT index_file, source_url FROM links"):
            parts = urlsplit(url)
            if parts.hostname not in ARCHIVE_HOSTS or not parts.path.lower().startswith("/eskiler/"):
                continue
            archive_path = parts.path.split("/")
            match = SUPPLEMENT.fullmatch(archive_path[-1])
            if not match:
                continue
            linked_day, supplement = match.groups()
            parent_day = index_file.removesuffix(".htm")
            if (parent_day.isdigit() and len(parent_day) == 8 and linked_day[4:] == parent_day[4:]
                    and archive_path[2:-1] == [parent_day[:4], parent_day[4:6]]):
                # Some same-day notices contain the right year in the directory only.
                linked_day = parent_day
            if FIRST_DAY.strftime("%Y%m%d") <= linked_day <= SNAPSHOT.strftime("%Y%m%d"):
                filename = linked_day + supplement.upper() + ".htm"
                if filename.lower() not in cached:
                    gaps[filename].add(f"{index_file} {url}")
    return dict(gaps)


def is_index(filename: str, payload: bytes) -> bool:
    parser = IndexLinks()
    parser.feed(payload.decode("windows-1254", errors="replace"))
    parser.close()
    parser.finish_link()
    stem = filename[:-4].lower()
    return any(
        re.fullmatch(re.escape(stem) + r"(?:-\d+\.(?:htm|pdf)|\.pdf)",
                     urlsplit(href).path.rsplit("/", 1)[-1].lower())
        for href, _, _ in parser.links
    )


def recover(filename: str, directory: Path, delay: float) -> tuple[str, str]:
    path = directory / filename
    if path.exists() and is_index(filename, path.read_bytes()):
        return "recovered", ""
    time.sleep(delay)
    url = archive_url(filename)
    try:
        request = Request(url, headers={"User-Agent": "TSIAV academic dataset coverage audit"})
        with urlopen(request, timeout=12) as response:
            payload = response.read()
    except HTTPError as exc:
        return f"http_{exc.code}", ""
    except (URLError, OSError) as exc:
        return "request_failed", str(exc)
    if not is_index(filename, payload):
        return "unexpected_page", ""
    path.write_bytes(payload)
    return "recovered", ""


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inventory", type=Path, default=ROOT / "tmp/coverage/index_inventory.sqlite")
    parser.add_argument("--output", type=Path, default=ROOT / "tmp/coverage/supplement_gaps.csv")
    parser.add_argument("--resolutions", type=Path, default=ROOT / "data/audit/supplement_index_link_resolutions.csv")
    parser.add_argument("--recover-to", type=Path)
    parser.add_argument("--delay", type=float, default=2.3)
    args = parser.parse_args()
    if args.delay < 0:
        parser.error("--delay must be non-negative")
    gaps = find_gaps(args.inventory)
    with args.resolutions.open(encoding="utf-8-sig", newline="") as handle:
        resolutions = {row["index_file"]: row for row in csv.DictReader(handle)}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    if args.recover_to:
        args.recover_to.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["index_file", "official_url", "status", "detail", "linked_from"])
        for filename, evidence in sorted(gaps.items()):
            if resolution := resolutions.get(filename):
                result = "explained_link"
                detail = " ".join(resolution[key] for key in ("resolution", "source_url", "corroborating_url"))
            else:
                result, detail = recover(filename, args.recover_to, args.delay) if args.recover_to else ("pending", "")
            writer.writerow([filename, archive_url(filename), result, detail, " | ".join(sorted(evidence))])
            handle.flush()
            if args.recover_to:
                print(filename, result, flush=True)
    explained = gaps.keys() & resolutions.keys()
    print(f"{len(gaps)} linked indexes absent from inventory, {len(explained)} explained links. Report: {args.output}")


if __name__ == "__main__":
    main()
