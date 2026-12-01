"""Inventory every hyperlink in the fixed Resmî Gazete index cache for coverage review."""

from __future__ import annotations

import argparse
import csv
import hashlib
import re
import sqlite3
import tempfile
import unicodedata
from contextlib import closing
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin


ROOT = Path(__file__).resolve().parents[1]
INDEX_NAME = re.compile(r"(\d{8})(?:M\d+)?\.htm", re.IGNORECASE)
FIRST_DAY = date(2010, 1, 1)
SNAPSHOT = date(2026, 11, 13)


def fold_title(value: str) -> str:
    text = unicodedata.normalize("NFKD", value.casefold().replace("ı", "i"))
    return "".join(char for char in text if not unicodedata.combining(char))


class IndexLinks(HTMLParser):
    """Retain link occurrences, including untitled and implicitly closed anchors."""

    def __init__(self) -> None:
        super().__init__()
        self.links: list[tuple[str, str, str]] = []
        self.href: str | None = None
        self.parts: list[str] = []
        self.outside_link: list[str] = []
        self.heading = ""

    def read_heading(self) -> None:
        text = " ".join("".join(self.outside_link).split())
        self.outside_link.clear()
        if text.isupper() and len(text) <= 100:
            self.heading = fold_title(text)

    def finish_link(self) -> None:
        if self.href is not None:
            self.links.append((self.href, " ".join("".join(self.parts).split()), self.heading))
        self.href = None
        self.parts.clear()

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.finish_link()
            self.read_heading()
            self.href = dict(attrs).get("href")
        elif tag in {"p", "div", "tr", "td", "li", "h1", "h2", "h3"} and self.href is None:
            self.read_heading()
        elif tag == "br":
            (self.parts if self.href is not None else self.outside_link).append(" ")

    def handle_endtag(self, tag):
        if tag == "a":
            self.finish_link()
        elif tag in {"p", "div", "tr", "td", "li", "h1", "h2", "h3"} and self.href is None:
            self.read_heading()

    def handle_data(self, data):
        if self.href is not None:
            self.parts.append(data)
        else:
            self.outside_link.append(data)


def build_inventory(index_dir: Path, database: Path, supplement_dir: Path | None = None) -> tuple[int, int]:
    paths = {path.name.lower(): path for path in index_dir.iterdir() if path.is_file()}
    if supplement_dir is not None:
        for path in supplement_dir.iterdir():
            if path.is_file():
                paths.setdefault(path.name.lower(), path)
    with closing(sqlite3.connect(database)) as conn, conn:
        conn.executescript("""
            CREATE TABLE issues (
                index_file TEXT PRIMARY KEY, index_date TEXT NOT NULL,
                source_url TEXT NOT NULL, sha256 TEXT NOT NULL, link_count INTEGER NOT NULL
            );
            CREATE TABLE links (
                index_file TEXT NOT NULL REFERENCES issues, position INTEGER NOT NULL,
                href TEXT NOT NULL, source_url TEXT NOT NULL, title TEXT NOT NULL,
                heading TEXT NOT NULL,
                PRIMARY KEY (index_file, position)
            );
        """)
        for path in sorted(paths.values(), key=lambda source: source.name.lower()):
            match = INDEX_NAME.fullmatch(path.name)
            if not match:
                continue
            day_key = match[1]
            day = date.fromisoformat(day_key)
            if not FIRST_DAY <= day <= SNAPSHOT:
                continue
            index_url = f"https://www.resmigazete.gov.tr/eskiler/{day_key[:4]}/{day_key[4:6]}/{path.name}"
            payload = path.read_bytes()
            parser = IndexLinks()
            parser.feed(payload.decode("windows-1254", errors="replace"))
            parser.close()
            parser.finish_link()
            conn.execute(
                "INSERT INTO issues VALUES (?, ?, ?, ?, ?)",
                (path.name, day.isoformat(), index_url, hashlib.sha256(payload).hexdigest(), len(parser.links)),
            )
            conn.executemany(
                "INSERT INTO links VALUES (?, ?, ?, ?, ?, ?)",
                ((path.name, pos, href, urljoin(index_url, href), title, heading)
                 for pos, (href, title, heading) in enumerate(parser.links, start=1)),
            )
        conn.execute("CREATE INDEX links_by_url ON links(source_url)")
        issues, links = conn.execute("SELECT count(*), sum(link_count) FROM issues").fetchone()
        if not issues:
            raise ValueError(f"No in-period index files found in {index_dir}")
        return issues, links


def check_omission_sources(database: Path, controls: Path) -> tuple[int, int]:
    with controls.open(encoding="utf-8-sig", newline="") as handle:
        instruments = list(csv.DictReader(handle))
    sources = {row["source_url"] for row in instruments}
    if not sources:
        raise ValueError(f"No omission controls in {controls}")
    with closing(sqlite3.connect(database)) as conn:
        for url in sorted(sources):
            indexed = conn.execute(
                "SELECT 1 FROM links WHERE source_url = ? AND title != '' LIMIT 1", (url,)
            ).fetchone()
            if not indexed:
                raise ValueError(f"Known omission source missing from inventory: {url}")
    return len(sources), len(instruments)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--index-dir", type=Path, default=ROOT / "data/raw/index")
    parser.add_argument("--supplement-dir", type=Path, help="Read separately recovered indexes alongside the cache.")
    parser.add_argument("--output", type=Path, default=ROOT / "tmp/coverage/index_inventory.sqlite")
    parser.add_argument("--check-omissions", action="store_true",
                        help="Check that all gazette URLs in the v1.0.1 omissions list were recovered.")
    args = parser.parse_args()
    if args.output.suffix != ".sqlite":
        parser.error("--output must name a .sqlite inventory")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.output.parent) as staging:
        database = Path(staging) / "inventory.sqlite"
        issues, links = build_inventory(args.index_dir, database, args.supplement_dir)
        if args.check_omissions:
            sources, instruments = check_omission_sources(
                database, ROOT / "data/audit/known_omissions_v1_0_1.csv"
            )
            print(f"Recovered {sources} source URLs for {instruments} known missing instruments.")
        database.replace(args.output)
    print(f"{issues:,} indexes, {links:,} hyperlink occurrences. Inventory: {args.output}")


if __name__ == "__main__":
    main()
