"""Shortlist Gazette notice pages for manual entry-into-force verification."""

from __future__ import annotations

import argparse
import csv
import json
import re
from collections import defaultdict
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

from build_index_inventory import ROOT, fold_title
from screen_coverage_pilot import read_csv


MONTHS = "ocak subat mart nisan mayis haziran temmuz agustos eylul ekim kasim aralik".split()
MONTH_NUMBER = {month: number for number, month in enumerate(MONTHS, 1)}
DATE_PATTERN = re.compile(
    r"(?<!\d)(\d{1,2})\s*[/.-]\s*(\d{1,2})\s*[/.-]\s*((?:19|20)\d{2})(?!\d)|"
    rf"(?<!\d)(\d{{1,2}})\s*({'|'.join(MONTHS)})\s*((?:19|20)\d{{2}})(?!\d)"
)
SCOPE_SIGNAL = re.compile(
    r"\basker(?:i|lik)\b|\bsavunma\b|\btatbikat|\bdenizalti|\bharp\b|"
    r"\bsilahli kuvvet|\bjandarma|\bsahil guvenlik|\bkanun uygulama|\bpolis"
)
CORRECTION_SIGNAL = re.compile(r"sayili.{0,110}(?:eki|ekli) liste.{0,100}sirasinda.{0,90}ibaresi")
COUNTRY_QUALIFIER = re.compile(r" (?:cumhuriyeti|kralligi|sultanligi|devleti)$")
STOP_WORDS = set(
    "turkiye cumhuriyeti hukumeti ile ve arasinda arasindaki adina ileye devletleri devleti "
    "cumhuriyet kralligi birlik iliskin konusunda hakkinda dair anlasma anlasmasi "
    "hukumet baskanligi bakanligi tarafindan teknik duzenleme".split()
)


def page_dates(text: str) -> set[str]:
    dates = set()
    for day, month, year, written_day, written_month, written_year in DATE_PATTERN.findall(text):
        try:
            if day:
                calendar_date = date(int(year), int(month), int(day))
            else:
                calendar_date = date(int(written_year), MONTH_NUMBER[written_month], int(written_day))
        except ValueError:
            continue
        dates.add(calendar_date.isoformat())
    return dates


def write_rows(path: Path, rows: list[dict], fields: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def content_words(text: str) -> set[str]:
    return {token for token in re.findall(r"[a-z]{3,}", text) if token not in STOP_WORDS}


def match_title(text: str, aliases: list[re.Pattern], words: set[str]) -> tuple[int, str]:
    best = (0, "")
    for alias in aliases:
        for hit in alias.finditer(text):
            context = text[max(0, hit.start() - 35):hit.end() + 240]
            if SCOPE_SIGNAL.search(context):
                count = len(words & content_words(context))
                if count > best[0]:
                    best = count, context
    return best


def match_split_title(
    text: str, aliases: list[re.Pattern], words: set[str], page_words: set[str]
) -> tuple[int, str]:
    """Shortlist a scanned page when OCR separates words from the same title."""
    overlap = len(words & page_words)
    if overlap < min(4, len(words)) or overlap * 2 < len(words):
        return 0, ""
    for alias in aliases:
        hit = alias.search(text)
        if hit:
            return overlap, text[max(0, hit.start() - 130):hit.end() + 240]
    return 0, ""


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    cache = ROOT / "tmp/coverage"
    parser.add_argument("--notices", type=Path, default=cache / "entry_extract.json")
    parser.add_argument("--annexes", type=Path, default=cache / "entry_annex_extract.json")
    parser.add_argument("--ocr", type=Path, action="append",
                        help="OCR result CSV. Repeat to add another set of source pages.")
    parser.add_argument("--inline-tables", type=Path, default=cache / "entry_image_tables",
                        help="Optional folder with OCR text named after its parent HTML publication.")
    parser.add_argument("--output", type=Path, default=cache / "entry_date_candidates.csv")
    parser.add_argument("--corrections", type=Path, default=cache / "entry_date_corrections.csv")
    args = parser.parse_args()

    notices = json.loads(args.notices.read_text(encoding="utf-8"))
    annexes = json.loads(args.annexes.read_text(encoding="utf-8"))
    source_meta = {row["source_url"]: row for row in notices + annexes}
    pages = {(row["source_url"], "html"): row["text"] for row in notices
             if urlsplit(row["source_url"]).path.lower().endswith((".htm", ".html"))}
    for url, _ in list(pages):
        table = args.inline_tables / (Path(urlsplit(url).path).stem + ".txt")
        if table.is_file():
            pages[url, "inline image"] = table.read_text(encoding="utf-8-sig")
    for ocr in args.ocr or [cache / "entry_pdf_ocr.csv", cache / "entry_annex_ocr.csv"]:
        for row in read_csv(ocr):
            if row["source_url"] not in source_meta:
                raise ValueError(f"Unknown OCR source at {row['source_url']}")
            if row["status"] == "ok":
                pages[row["source_url"], row["page"]] = row["text"]

    partner_aliases: dict[str, list[re.Pattern]] = defaultdict(list)
    split_aliases: dict[str, list[re.Pattern]] = defaultdict(list)
    for row in read_csv(ROOT / "data/reference/partner_aliases.csv"):
        alias = fold_title(row["alias_tr"])
        suffix = "[a-z]*" if len(alias.rsplit(" ", 1)[-1]) >= 4 else ""
        partner_aliases[row["iso3"]].append(re.compile(rf"\b{re.escape(alias)}{suffix}\b"))
        short_alias = COUNTRY_QUALIFIER.sub("", alias)
        split_aliases[row["iso3"]].append(re.compile(rf"\b{re.escape(short_alias)}\b"))
    signature_corrections = {
        row["agreement_id"]: (row["first_signature_date"], row["last_signature_date"])
        for row in read_csv(ROOT / "data/audit/signature_date_corrections.csv")
    }
    agreements = []
    for row in read_csv(ROOT / "data/final/tsiav_2010_2026_extended.csv"):
        code = row["partner"][-4:-1]
        signatures = signature_corrections.get(row["id"], (row["date_signed"],))
        agreements.append((row, code, content_words(fold_title(row["title_tr"])), signatures))
    verified = {row["agreement_id"]: row
                for row in read_csv(ROOT / "data/audit/entry_into_force_evidence.csv")}
    reviewed = {(row["agreement_id"], row["source_url"], row["page"]): row["review_status"]
                for row in read_csv(ROOT / "data/audit/entry_notice_match_reviews.csv")}

    candidates = []
    corrections = []
    for (url, page), text in pages.items():
        text = fold_title(text)
        source = source_meta[url]
        for match in CORRECTION_SIGNAL.finditer(text):
            corrections.append({
                "source_url": url, "page": page, "rg_date": source["rg_date"],
                "context": text[max(0, match.start() - 45):match.end() + 140],
            })
        if not SCOPE_SIGNAL.search(text):
            continue
        dates = page_dates(text)
        page_words = content_words(text)
        for row, code, words, signatures in agreements:
            agreement_id = row["id"]
            signed = signatures[-1]
            if signed and signed > source["rg_date"]:
                continue
            overlap, context = match_title(text, partner_aliases[code], words)
            match_basis = "near_partner"
            if overlap < min(3, len(words)):
                overlap, context = match_split_title(text, split_aliases[code], words, page_words)
                match_basis = "split_title_on_page"
            if words and overlap >= min(3, len(words)):
                evidence = verified.get(agreement_id)
                review_status = reviewed.get((agreement_id, url, page), "pending")
                if evidence and (evidence["source_url"], evidence["pdf_page"] or "inline image") == (url, page):
                    review_status = "verified"
                candidates.append({
                    "agreement_id": agreement_id, "partner_code": code, "date_signed": signed,
                    "signature_on_page": not dates.isdisjoint(signatures), "title_words_matched": overlap,
                    "match_basis": match_basis, "title_tr": row["title_tr"], "context": context, "page": page,
                    "source_url": url, "publication_url": source.get("parent_source_url", url),
                    "rg_date": source["rg_date"], "agreement_has_verified_date": evidence is not None,
                    "review_status": review_status,
                })
    candidates.sort(key=lambda row: (row["review_status"] != "pending", row["agreement_has_verified_date"],
                                     not row["signature_on_page"], row["match_basis"] != "near_partner",
                                     -row["title_words_matched"], row["rg_date"],
                                     row["source_url"], row["page"], row["agreement_id"]))
    fields = [
        "agreement_id", "partner_code", "date_signed", "signature_on_page", "title_words_matched", "match_basis",
        "title_tr", "context", "page", "source_url", "publication_url", "rg_date",
        "agreement_has_verified_date", "review_status",
    ]
    write_rows(args.output, candidates, fields)
    write_rows(args.corrections, corrections, ["source_url", "page", "rg_date", "context"])
    print(f"{len(pages)} source pages checked for {len(agreements)} agreements. "
          f"Wrote {len(candidates)} page-level matches and {len(corrections)} possible corrections "
          "for visual review.")


if __name__ == "__main__":
    main()
