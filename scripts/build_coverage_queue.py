"""Build a publication review queue from the Gazette inventory and prior candidates."""

from __future__ import annotations

import argparse
import csv
import re
import sqlite3
from contextlib import closing
from pathlib import Path
from urllib.parse import urlsplit

from build_index_inventory import ROOT, check_omission_sources, fold_title


TREATY_SECTION = re.compile(
    r"(?:(?:milletlerarasi|uluslararasi) )?(?:andlasma|antlasma|anlasma|sozlesme)(?:lar|ler)?"
)
APPROVAL_TITLE = re.compile(r"onaylanmasi|onaylanmis|onaylanarak|yururluge girmesi|yururluk tarihi")
INSTRUMENT_TITLE = re.compile(r"anlasma|andlasma|antlasma|mutabakat|protokol|teknik duzenleme|teati edilen nota")
LAW_NUMBER = re.compile(r"^(\d{4})(?:\s|$)")
REVIEW_SIGNAL = re.compile(
    r"tatbikat|kuvvetler|kuvvetinin|askeri|savunma|muhimmat|harekat|silah|lojistik|harp|"
    r"genelkurmay|istihbarat|gizlilik dereceli|nakdi yardim|mali is ?birligi|ev sahibi ulke|"
    r"jandarma|sahil guvenlik|polis|ortaklik ve karsilikli yardim|susa beyannamesi"
)


def read_sources(path: Path) -> set[str]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return {
            url.strip()
            for row in csv.DictReader(handle)
            for url in row["source_url"].split(";")
            if url.strip()
        }


def queue_publications(conn: sqlite3.Connection, prior: set[str]) -> dict[str, dict[str, str]]:
    rows: dict[str, dict[str, str]] = {}
    query = """
        SELECT l.index_file, i.index_date, l.source_url, l.title, l.heading
        FROM links l JOIN issues i USING (index_file) ORDER BY l.index_file, l.position
    """
    for index_file, index_date, url, title, heading in conn.execute(query):
        path = urlsplit(url).path.lower()
        if not path.startswith("/eskiler/"):
            continue
        day = index_date.replace("-", "")
        indexed_document = re.fullmatch(rf"{day}(?:-?m\d+)?-\d+\.(?:html?|pdf)", path.rsplit("/", 1)[-1])
        section = heading.strip(": ")
        treaty_section = bool(TREATY_SECTION.fullmatch(section))
        law_section = section in {"kanun", "kanunlar"}
        ordinary_index = re.fullmatch(r"\d{8}(?:m\d+)?\.(?:htm|pdf)", path.rsplit("/", 1)[-1])
        if not (indexed_document or ((treaty_section or law_section) and not ordinary_index) or url in prior):
            continue

        folded = fold_title(title)
        law_number_match = LAW_NUMBER.match(title)
        law_number = law_number_match[1] if law_number_match else ""
        reasons = []
        if treaty_section:
            reasons.append("treaty_section")
        if law_section:
            reasons.append("law_section")
        if APPROVAL_TITLE.search(folded):
            reasons.append("legal_approval_language")
        if INSTRUMENT_TITLE.search(folded):
            reasons.append("instrument_language")
        if url in prior:
            reasons.append("prior_candidate")
        if not title:
            reasons.append("missing_title")
        if not reasons:
            continue

        if url in rows:
            previous = rows[url]
            previous["basis"] = ";".join(sorted(set(previous["basis"].split(";")) | set(reasons)))
            if law_number and not previous["index_law_no"]:
                previous["index_law_no"] = law_number
            if len(title) > len(previous["title_tr"]):
                previous.update(title_tr=title, index_file=index_file, rg_date=index_date, heading=heading)
        else:
            rows[url] = {
                "index_file": index_file, "rg_date": index_date, "source_url": url,
                "heading": heading, "title_tr": title, "basis": ";".join(sorted(reasons)),
                "index_law_no": law_number,
            }
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inventory", type=Path, default=ROOT / "tmp/coverage/index_inventory.sqlite")
    parser.add_argument("--output", type=Path, default=ROOT / "tmp/coverage/publication_queue.csv")
    args = parser.parse_args()
    controls = ROOT / "data/audit/known_omissions_v1_0_1.csv"
    prior = read_sources(ROOT / "data/interim/candidates_full.csv")
    published = read_sources(ROOT / "data/final/tsiav_2010_2026_extended.csv")
    control_urls = read_sources(controls)
    check_omission_sources(args.inventory, controls)
    with closing(sqlite3.connect(args.inventory.resolve().as_uri() + "?mode=ro", uri=True)) as conn:
        rows = queue_publications(conn, prior)
    missing_prior = prior - rows.keys()
    missing_release = published - rows.keys()
    missing_controls = control_urls - rows.keys()
    if missing_prior or missing_release or missing_controls:
        raise ValueError(f"Missing references: prior={sorted(missing_prior)}, "
                         f"release={sorted(missing_release)}, controls={sorted(missing_controls)}")

    fields = [
        "index_file", "rg_date", "source_url", "heading", "title_tr", "index_law_no", "basis",
        "review_signal", "prior_candidate", "published_release", "known_omission",
    ]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for url, row in rows.items():
            writer.writerow({
                **row,
                "review_signal": bool(REVIEW_SIGNAL.search(fold_title(row["title_tr"]))),
                "prior_candidate": url in prior,
                "published_release": url in published,
                "known_omission": url in control_urls,
            })
    print(f"{len(rows):,} review publications, including all {len(prior):,} prior candidates, "
          f"{len(published):,} release URLs and {len(control_urls)} control URLs.")


if __name__ == "__main__":
    main()
