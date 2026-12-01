"""Screen the grant review batch by the stated subject and type of publication."""

from __future__ import annotations

import argparse
import csv
import re
from collections import Counter
from pathlib import Path

from build_index_inventory import ROOT, fold_title
from screen_coverage_pilot import read_csv


TITLE_GROUPS = (
    ("domestic_measure", re.compile(
        r"5201 sayili kanun geregince kontrole tabi|silahli kuvvetler ihtiyac fazlasi mal ve hizmetlerinin satis|"
        r"hibe ve yardim odemelerine iliskin esaslar hakkinda yonetmelik|"
        r"acele kamulastirilmasi hakkinda karar|turkiye gumruk bolgesinden transit gecisine"
    )),
    ("public_health", re.compile(
        r"saglik alaninda hibe|covid-19 salgini sebebiyle|koyun keci cicek asisinin|ebola virusu salgini"
    )),
    ("bank_or_development_agency", re.compile(
        r"dunya bankasi|imar ve kalkinma bankasi|avrupa konseyi kalkinma bankasi|alman kalkinma bankasi|"
        r"islam kalkinma bankasi|avrupa imar ve kalkinma bankasi|birlesmis milletler kalkinma programi|"
        r"avrupa yatirim bankasi|arap ekonomik kalkinma kuveyt fonu|ekonomik isbirligi ve kalkinma orgutu|"
        r"fransiz kalkinma ajansi|uluslararasi tarimsal kalkinma fonu|ekonomik isbirligi teskilati|"
        r"islam isbirligi teskilati|alman uluslararasi isbirligi kurumu|kuveyt kizilayi"
    )),
    ("specified_civilian_project", re.compile(
        r"brusella ve diger hayvan hastaliklari|taskin tahmini ve erken uyari|belediye altyapi|"
        r"ormancilik alaninda|okul insaati ve techizatina|sel ve su taskinlari|sondaj makine|"
        r"uluslararasi para fonu.{1,32}vadesi gecmis borc|tek saglik stratejisi"
    )),
)
MILITARY_CONTEXT = re.compile(r"\basker|\bsavunma\b|\bkuvvetler|\btatbikat|\blojistik hibe|\bjandarma|\bpolis")


def triage(title: str) -> tuple[str, str]:
    folded = fold_title(title)
    for group, pattern in TITLE_GROUPS:
        match = pattern.search(folded)
        if match and (group == "domestic_measure" or not MILITARY_CONTEXT.search(folded)):
            return group, match[0]
    return "source_review", ""


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=ROOT / "tmp/coverage/coverage_review_grant_or_equipment.csv")
    parser.add_argument("--output", type=Path, default=ROOT / "tmp/coverage/grant_title_triage.csv")
    args = parser.parse_args()
    rows = read_csv(args.input)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    counts: Counter[str] = Counter()
    with args.output.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["source_url", "rg_date", "title_tr", "title_group", "matched_phrase"])
        for row in rows:
            group, phrase = triage(row["title_tr"])
            writer.writerow([row["source_url"], row["rg_date"], row["title_tr"], group, phrase])
            counts[group] += 1
    for group, total in sorted(counts.items()):
        print(f"{group}: {total}")


if __name__ == "__main__":
    main()
