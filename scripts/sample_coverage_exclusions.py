"""Select a fixed, stratified recheck sample from a publication review CSV."""

from __future__ import annotations

import argparse
import csv
from collections import defaultdict
from hashlib import sha256
from pathlib import Path

from build_index_inventory import ROOT
from screen_coverage_pilot import read_csv


SEED = "tsiav-coverage-pilot-exclusions-2026-11-22"
YEARS = ("2017", "2025")
STRATA = ("screen_out", "prior_decision")
PER_STRATUM = 8
COVERAGE_SEED = "tsiav-full-title-exclusions-v1"
COVERAGE_PERIODS = ((2010, 2015), (2016, 2020), (2021, 2024), (2025, 2026))
COVERAGE_STRATA = ("law", "treaty", "other")
COVERAGE_PER_STRATUM = 10


def coverage_channel(row: dict[str, str]) -> str:
    basis = row["basis"].split(";")
    if "law_section" in basis:
        return "law"
    if "treaty_section" in basis:
        return "treaty"
    return "other"


def sample_rows(rows, design):
    if design == "coverage":
        rows = [row for row in rows if row["batch"] == "provisional_title_exclusion"]
        periods = [(f"{first}-{last}", first, last) for first, last in COVERAGE_PERIODS]
        strata, size, seed = COVERAGE_STRATA, COVERAGE_PER_STRATUM, COVERAGE_SEED
        classifier = coverage_channel
    else:
        periods = [(year, int(year), int(year)) for year in YEARS]
        strata, size, seed = STRATA, PER_STRATUM, SEED
        classifier = lambda row: row["disposition"]
    for period, first, last in periods:
        for stratum in strata:
            population = [
                row for row in rows
                if first <= int(row["rg_date"][:4]) <= last and classifier(row) == stratum
            ]
            ranked = [(sha256(f"{seed}\n{row['source_url']}".encode()).hexdigest(), row) for row in population]
            for rank, (digest, row) in enumerate(sorted(ranked, key=lambda item: item[0])[:size], 1):
                yield {
                    "sample_id": f"{period}-{stratum}-{rank:02}",
                    "rg_date": row["rg_date"],
                    "source_url": row["source_url"],
                    "title_tr": row["title_tr"],
                    "stratum": stratum,
                    "population_size": len(population),
                    "selection_hash": digest,
                }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--review", type=Path, default=ROOT / "tmp/coverage/pilot_publication_review.csv")
    parser.add_argument("--design", choices=("pilot", "coverage"), default="pilot")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--annex-queue", action="append", type=Path, default=[],
                        help="Add directly linked official annex URLs from an extraction queue. Can be repeated.")
    args = parser.parse_args()
    rows = read_csv(args.review)
    fields = ["sample_id", "rg_date", "source_url", "title_tr", "stratum", "population_size", "selection_hash"]
    annexes = defaultdict(set)
    for queue in args.annex_queue:
        for row in read_csv(queue):
            annexes[row["parent_source_url"]].add(row["source_url"])
    if args.annex_queue:
        fields.append("official_annex_urls")
    with args.output.open("x", encoding="utf-8", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for row in sample_rows(rows, args.design):
            if args.annex_queue:
                row["official_annex_urls"] = ";".join(sorted(annexes[row["source_url"]]))
            writer.writerow(row)


if __name__ == "__main__":
    main()
