"""List candidate instruments with an open effective date and their latest evidence."""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from pathlib import Path

from build_audit_release_candidate import AUDIT, EXTENDED, ROOT, read_csv, write_csv


REPORT_FIELDS = [
    "agreement_id", "partner", "layer", "title_tr", "date_signed", "entry_rule",
    "clause_article", "clause_source", "status", "external_finding_types", "external_sources",
]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    coverage = ROOT / "tmp/coverage"
    parser.add_argument("--candidate", type=Path, default=coverage / "release_candidate" / EXTENDED)
    parser.add_argument("--output", type=Path, default=coverage / "open_entry_dates.csv")
    args = parser.parse_args()

    candidate = read_csv(args.candidate)
    by_id = {row["id"]: row for row in candidate}
    clause_reviews = read_csv(AUDIT / "entry_clause_reviews.csv")
    clauses = {row["agreement_id"]: row for row in clause_reviews}
    if len(by_id) != len(candidate) or len(clauses) != len(clause_reviews):
        raise ValueError("Duplicate agreement ID in the candidate or clause review")
    external = defaultdict(list)
    for review in read_csv(AUDIT / "entry_external_source_reviews.csv"):
        row_id = review["agreement_id"]
        if row_id not in by_id:
            raise ValueError(f"External review without a candidate row: {row_id}")
        if review["finding_type"] in {"verified_effective_date", "corroborated_effective_date"}:
            if not review["reported_date"] or review["reported_date"] != by_id[row_id]["date_in_force"]:
                raise ValueError(f"Confirmed external effective date differs from the candidate: {row_id}")
        external[row_id].append(review)

    report = []
    for row in candidate:
        if row["date_in_force"]:
            continue
        row_id = row["id"]
        clause = clauses[row_id]
        location = clause["source_url"]
        if clause["pdf_page"]:
            location += f"#page={clause['pdf_page']}"
        reviews = external[row_id]
        kinds = set(review["finding_type"] for review in reviews)
        status = "exact_date_unverified"
        if "conflicting_effective_date" in kinds:
            status = "conflicting_official_sources"
        report.append({
            "agreement_id": row_id,
            "partner": row["partner"],
            "layer": "core" if row["core_sample"] == "true" else "extended_only",
            "title_tr": row["title_tr"],
            "date_signed": row["date_signed"],
            "entry_rule": clause["entry_rule"],
            "clause_article": clause["article"],
            "clause_source": location,
            "status": status,
            "external_finding_types": ";".join(sorted(kinds)),
            "external_sources": ";".join(review["source_url"] for review in reviews),
        })

    args.output.parent.mkdir(parents=True, exist_ok=True)
    write_csv(args.output, report, REPORT_FIELDS)
    print(f"{len(report)} open effective dates")
    for status, count in sorted(Counter(row["status"] for row in report).items()):
        print(f"{status}: {count}")


if __name__ == "__main__":
    main()
