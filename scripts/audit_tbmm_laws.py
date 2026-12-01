"""Cross-check Gazette candidate law numbers against the Turkish Parliament register."""

from __future__ import annotations

import argparse
import csv
import json
import re
import time
from datetime import date
from html import unescape
from pathlib import Path
from urllib.error import URLError
from urllib.parse import urlencode, urljoin, urlsplit
from urllib.request import Request, urlopen

from build_index_inventory import FIRST_DAY, ROOT, SNAPSHOT, fold_title


TBMM = "https://www.tbmm.gov.tr"
LAW_LINK = re.compile(r'<a href="([^"]+)">\s*(\d+)\s*</a>', re.IGNORECASE)
PUBLICATION_DATE = re.compile(r"Resmi Gazete Tarihi (\d{2})/(\d{2})/(\d{4})")
LAW_BUNDLE = re.compile(r"bazi (?:anlasma|andlasma|antlasma).+kanunlar")
BUNDLE_LAW_NUMBER = re.compile(r"\bKanun No\.?\s+(\d{4})\s+Kabul Tarihi", re.IGNORECASE)
TREATY_APPROVAL = re.compile(r"\bonaylanmasinin\s+uygun\s+bulun")


def plain_html(page: str) -> str:
    return " ".join(unescape(re.sub(r"<[^>]+>", " ", page)).split())


def publication_date(url: str, cache_file: Path) -> tuple[str, str]:
    if cache_file.exists():
        return cache_file.read_text(encoding="utf-8").strip(), "detail_cached"
    time.sleep(1)
    request = Request(url, headers={"User-Agent": "TSIAV academic dataset coverage audit"})
    try:
        with urlopen(request, timeout=12) as response:
            page = response.read().decode("utf-8")
    except (URLError, OSError):
        return "", "detail_request_failed"
    match = PUBLICATION_DATE.search(plain_html(page))
    if not match:
        return "", "detail_date_missing"
    day, month, year = match.groups()
    iso = date(int(year), int(month), int(day)).isoformat()
    cache_file.write_text(iso, encoding="utf-8")
    return iso, "detail_fetched"


def fetch_year(start: date, end: date):
    params = {
        "ResmiGazetedeYayimiBaslangicTarihi": start.strftime("%d/%m/%Y"),
        "ResmiGazetedeYayimiBitisTarihi": end.strftime("%d/%m/%Y"),
        "start": 0,
        "length": 100,
        "draw": 1,
    }
    while True:
        query = urlencode(params)
        request = Request(f"{TBMM}/Yasama/Kanun-Sorgu-Sonuc-Sayfa?{query}", headers={
            "X-Requested-With": "XMLHttpRequest",
            "User-Agent": "TSIAV academic dataset coverage audit",
        })
        with urlopen(request, timeout=20) as response:
            result = json.load(response)
        rows = result["data"]
        yield from rows
        params["start"] += len(rows)
        if params["start"] >= result["recordsFiltered"]:
            return
        if not rows:
            raise ValueError(f"TBMM returned an incomplete result for {start.year}")
        time.sleep(1)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--queue", type=Path, default=ROOT / "tmp/coverage/publication_queue.csv")
    parser.add_argument("--cache", type=Path, default=ROOT / "tmp/coverage/tbmm")
    parser.add_argument("--output", type=Path, default=ROOT / "tmp/coverage/tbmm_crosscheck.csv")
    parser.add_argument("--start-year", type=int, default=FIRST_DAY.year)
    parser.add_argument("--end-year", type=int, default=SNAPSHOT.year)
    parser.add_argument("--resolve-unmatched", action="store_true",
                        help="Retrieve unmatched law detail dates and flag possible batch publications.")
    parser.add_argument("--bundle-dir", type=Path,
                        help="Read locally retrieved Gazette HTML pages containing multiple laws.")
    args = parser.parse_args()
    if not FIRST_DAY.year <= args.start_year <= args.end_year <= SNAPSHOT.year:
        parser.error("Select an ordered range of years within the dataset snapshot.")
    args.cache.mkdir(parents=True, exist_ok=True)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    by_year_and_number = {}
    by_bundle_law_number = {}
    bundles_by_date = {}
    with args.queue.open(encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            if row["index_law_no"]:
                key = (row["rg_date"][:4], row["index_law_no"])
                by_year_and_number.setdefault(key, []).append(row["source_url"])
            if LAW_BUNDLE.search(fold_title(row["title_tr"])):
                bundles_by_date.setdefault(row["rg_date"], []).append(row["source_url"])
                if args.bundle_dir:
                    filename = Path(urlsplit(row["source_url"]).path).name
                    document = args.bundle_dir / filename
                    if document.is_file():
                        content = plain_html(document.read_bytes().decode("windows-1254", errors="replace"))
                        numbers = BUNDLE_LAW_NUMBER.findall(content)
                        if not numbers:
                            raise ValueError(f"No numbered laws found in {document}")
                        for number in numbers:
                            key = (row["rg_date"][:4], number)
                            by_bundle_law_number.setdefault(key, []).append(row["source_url"])
    with args.output.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["publication_year", "law_no", "date_accepted", "title_tbmm",
                         "is_treaty_approval", "tbmm_url", "gazette_queue_urls",
                         "tbmm_gazette_date", "same_day_bundle_urls", "match_status"])
        for year in range(args.start_year, args.end_year + 1):
            cache_file = args.cache / f"{year}.json"
            if cache_file.exists():
                rows = json.loads(cache_file.read_text(encoding="utf-8"))
            else:
                rows = list(fetch_year(date(year, 1, 1), min(date(year, 12, 31), SNAPSHOT)))
                cache_file.write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
                time.sleep(1)
            seen = set()
            for row in rows:
                match = LAW_LINK.fullmatch(row["kanunlarNoLink"].strip())
                if not match or match[2] in seen:
                    raise ValueError(f"Invalid or repeated TBMM law link for {year}: {row['kanunlarNoLink']}")
                href, number = match.groups()
                seen.add(number)
                title = row["basligi"]
                url = urljoin(TBMM, href)
                key = (str(year), number)
                matched = by_year_and_number.get(key, [])
                bundled = by_bundle_law_number.get(key, [])
                detail_date = ""
                bundle_urls = []
                status = "index_number_match" if matched else "unmatched"
                if bundled:
                    matched = sorted(set(matched + bundled))
                    status = "bundle_number_match"
                if not matched and args.resolve_unmatched:
                    detail_date, status = publication_date(url, args.cache / f"law_{number}_date.txt")
                    bundle_urls = bundles_by_date.get(detail_date, [])
                    if bundle_urls:
                        status = "same_day_bundle_review"
                writer.writerow([year, number, row["kabulTarihi"], title,
                                 bool(TREATY_APPROVAL.search(fold_title(title))),
                                 url, ";".join(matched), detail_date, ";".join(bundle_urls), status])
            handle.flush()
            print(f"{year}: {len(seen)} laws listed by publication date", flush=True)
    print(f"Comparison: {args.output}")


if __name__ == "__main__":
    main()
