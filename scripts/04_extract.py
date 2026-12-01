#!/usr/bin/env python3
"""Create readable text copies and a JSON manifest for candidate documents."""

from __future__ import annotations

import argparse
import csv
import html
import json
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote, urljoin, urlparse

from pypdf import PdfReader


class TextParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []
        self.links: list[str] = []
        self.ignored_depth = 0

    def handle_starttag(self, tag: str, attrs) -> None:
        if tag.lower() in {"style", "script"}:
            self.ignored_depth += 1
        if tag.lower() == "a":
            href = dict(attrs).get("href")
            if href:
                self.links.append(href)

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() in {"style", "script"} and self.ignored_depth:
            self.ignored_depth -= 1

    def handle_data(self, data: str) -> None:
        if not self.ignored_depth:
            self.parts.append(data)


def parse_html(payload: bytes) -> TextParser:
    source = payload.decode("windows-1254", errors="replace")
    parser = TextParser()
    parser.feed(source)
    return parser


def annex_links(url: str, links: list[str]) -> list[str]:
    parent = urlparse(url)
    results = []
    for link in links:
        resolved = urlparse(urljoin(url, quote(link.strip(), safe="/:%#?=&")))
        if (resolved.netloc == parent.netloc and resolved.scheme == parent.scheme
                and Path(resolved.path).parent == Path(parent.path).parent
                and resolved.path.lower().endswith(".pdf")):
            results.append(resolved._replace(fragment="").geturl())
    return list(dict.fromkeys(results))


def pdf_to_pages(path: Path, limit: int | None = None) -> tuple[list[str], int]:
    """Extract searchable text in the PDF's page order."""
    with path.open("rb") as file:
        pages = PdfReader(file).pages
        total = len(pages)
        selected = pages[:limit] if limit is not None else pages
        return [page.extract_text() or "" for page in selected], total


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--candidates", type=Path, default=Path("data/interim/candidates.csv"))
    parser.add_argument("--docs", type=Path, action="append",
                        help="Document cache directory. Repeat to look in several caches in order.")
    parser.add_argument("--report-pdf-pages", action="store_true",
                        help="Record per-page readable character counts and pages that may need OCR.")
    parser.add_argument("--pdf-page-limit", type=int,
                        help="Read only this many opening pages per PDF for an initial source review.")
    parser.add_argument("--annex-queue", type=Path,
                        help="Write a bulk-fetch queue of directly linked official PDF annexes.")
    parser.add_argument("--output", type=Path, default=Path("data/interim/extracted_docs.json"))
    args = parser.parse_args()
    if args.pdf_page_limit is not None and args.pdf_page_limit < 1:
        parser.error("--pdf-page-limit must be positive")

    with args.candidates.open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))

    doc_dirs = args.docs or [Path("data/raw/docs")]
    records = []
    annexes = []
    status_counts: dict[str, int] = {}
    for position, row in enumerate(rows, start=1):
        filename = Path(urlparse(row["source_url"]).path).name
        source = next((folder / filename for folder in doc_dirs if (folder / filename).is_file()),
                      doc_dirs[0] / filename)
        text = ""
        error = ""
        pdf_pages = []
        pdf_page_count = 0
        if not source.exists():
            status = "missing_file"
        else:
            try:
                if source.suffix.lower() == ".pdf":
                    pdf_pages, pdf_page_count = pdf_to_pages(source, args.pdf_page_limit)
                    text = re.sub(r"\s+", " ", " ".join(pdf_pages)).strip()
                else:
                    page = parse_html(source.read_bytes())
                    text = re.sub(r"\s+", " ", html.unescape(" ".join(page.parts))).strip()
                    if args.annex_queue:
                        for annex in annex_links(row["source_url"], page.links):
                            annexes.append({
                                "parent_source_url": row["source_url"], "source_url": annex,
                                "rg_date": row["rg_date"], "title_tr": row["title_tr"],
                            })
                if not text:
                    status = "empty_text"
                elif len(text) < 100:
                    status = "short_text"
                else:
                    status = "ok"
            except Exception as exc:  # Preserve the batch and log the document-level error.
                status = "extraction_error"
                error = repr(exc)

        status_counts[status] = status_counts.get(status, 0) + 1
        record = {
            **row,
            "local_file": str(source),
            "extraction_status": status,
            "text_length": len(text),
            "extraction_error": error,
            "text": text,
        }
        if args.report_pdf_pages or args.pdf_page_limit is not None:
            lengths = [sum(char.isalpha() for char in page) for page in pdf_pages]
            record["pdf_page_count"] = pdf_page_count
            record["pdf_page_letter_counts"] = lengths
            record["pdf_pages_with_little_text"] = [
                page for page, length in enumerate(lengths, 1) if length < 70
            ]
        records.append(record)
        if position % 50 == 0:
            print(f"Progress {position}/{len(rows)}: {status_counts}", flush=True)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(records, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    if args.annex_queue:
        args.annex_queue.parent.mkdir(parents=True, exist_ok=True)
        with args.annex_queue.open("w", encoding="utf-8-sig", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=["parent_source_url", "source_url", "rg_date", "title_tr"])
            writer.writeheader()
            writer.writerows(annexes)
        print(f"Found {len(annexes)} PDF links in HTML documents for {args.annex_queue}")
    print(
        f"Wrote {len(records)} extracted documents to {args.output}; "
        f"statuses={status_counts}"
    )


if __name__ == "__main__":
    main()
