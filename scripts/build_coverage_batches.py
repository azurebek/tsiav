"""Route the complete Gazette queue into reproducible review batches."""

from __future__ import annotations

import argparse
import csv
import re
from pathlib import Path

from audit_tbmm_laws import LAW_BUNDLE
from build_index_inventory import ROOT, fold_title
from screen_coverage_pilot import ENTRY_NOTICE, publication_decision, read_csv


GRANT_OR_EQUIPMENT = re.compile(r"\bhibe|\btechizat|\byedek parca|\bihtiyac fazlasi")
ENTRY_WRAPPER = re.compile(r"\byururluge (?:girmesi|konulmasi|konmasi|girmesine)\b")
BROAD_COOPERATION = re.compile(
    r"stratejik ortaklik|ortaklik ve karsilikli yardim|susa beyannamesi|dostluk ve is ?birligi|"
    r"(?:kapsamli|genel|teknik|guvenlik) is ?birligi|is ?birligi cerceve|denizcilik anlasmasi"
)
ANNEX_OR_NOTES = re.compile(r"\b(?:nota|mektup) teati|\bteati edilen nota|^\W*(?:ekli )?anlasmanin\b")
SECURITY_TITLE = re.compile(
    r"\b(?:teror|polis|jandarm|kolluk|sahil guvenlik|savunma|askeri|orgutlu suc|"
    r"sinirasan suc|uyusturucu|ic guvenlik|guvenlik isbirligi|kanun uygulay)\w*"
)
SECURITY_TITLE_RECHECK = "security_title_recheck"

BATCHES = (
    "scope_decision",
    "entry_date_notice",
    "grant_or_equipment",
    "entry_into_force_wrapper",
    "bundled_or_missing_title",
    "broad_cooperation",
    "annex_or_notes",
    "military_or_security_title",
    "other_source_review",
    "provisional_title_exclusion",
    "prior_review_recheck",
    "recorded",
)


def route(
    title: str, disposition: str, basis: str, reviewed: bool, review_signal: bool
) -> tuple[str, list[str]]:
    title = fold_title(title)
    signals = [
        batch
        for batch, matched in (
            ("entry_date_notice", ENTRY_NOTICE.search(title)),
            ("grant_or_equipment", GRANT_OR_EQUIPMENT.search(title)),
            ("entry_into_force_wrapper", ENTRY_WRAPPER.search(title)),
            ("bundled_or_missing_title", not title or LAW_BUNDLE.search(title)),
            ("broad_cooperation", BROAD_COOPERATION.search(title)),
            ("annex_or_notes", ANNEX_OR_NOTES.search(title)),
        )
        if matched
    ]
    if disposition == "scope_review":
        return "scope_decision", signals
    if reviewed or disposition in {"tracked_release", "confirmed_missing"}:
        return "recorded", signals
    if signals:
        return signals[0], signals
    if disposition == "prior_decision":
        return "prior_review_recheck", signals
    if disposition == "screen_out":
        return "provisional_title_exclusion", signals
    if basis == "ambiguous_or_military" or review_signal:
        return "military_or_security_title", signals
    return "other_source_review", signals


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--queue", type=Path, default=ROOT / "tmp/coverage/publication_queue_expanded.csv")
    parser.add_argument("--output", type=Path)
    parser.add_argument(
        "--batch", choices=(*BATCHES, SECURITY_TITLE_RECHECK),
        help="Write one batch for bulk fetching. Security title recheck screens provisional title exclusions.",
    )
    parser.add_argument(
        "--additional-decisions", action="append", type=Path, default=[],
        help="Reviewed publication CSV to merge with the pilot decisions. Repeat for each file.",
    )
    args = parser.parse_args()
    name = f"coverage_review_{args.batch}.csv" if args.batch else "coverage_review_batches.csv"
    output = args.output or ROOT / "tmp/coverage" / name
    prior = {row["source_url"]: row for row in read_csv(ROOT / "data/interim/review_full.csv")}
    rows = read_csv(args.queue)
    if not rows:
        raise ValueError("The publication queue is empty.")
    urls = {row["source_url"] for row in rows}
    if len(urls) != len(rows):
        raise ValueError("The publication queue has duplicate URLs.")

    manual = {}
    for path in [ROOT / "data/audit/pilot_publication_decisions.csv", *args.additional_decisions]:
        for decision in read_csv(path):
            url = decision["source_url"]
            if url not in urls or url in manual:
                raise ValueError(f"Unknown or repeated decision URL in {path}: {url}")
            manual[url] = decision
    recovered_approvals = {
        row["source_url"]: row for row in read_csv(ROOT / "data/audit/missing_approval_sources_v1_0_1.csv")
    }

    routed = {batch: [] for batch in BATCHES}
    for row in rows:
        url = row["source_url"]
        status, basis, reason, locator = publication_decision(row, prior, manual)
        approval = recovered_approvals.get(url)
        if approval and url not in manual:
            status, basis = "tracked_release", "recovered_approval"
            reason = f"Approval decision recovered for {approval['agreement_id']}."
            locator = f"PDF page {approval['pdf_page']}"
        batch, signals = route(row["title_tr"], status, basis, url in manual, row["review_signal"] == "True")
        routed[batch].append({
            **row, "batch": batch, "batch_signals": ";".join(signals),
            "disposition": status, "disposition_basis": basis, "reason": reason, "evidence_locator": locator,
        })
    fields = [*rows[0].keys(), "batch", "batch_signals", "disposition", "disposition_basis", "reason", "evidence_locator"]
    if args.batch == SECURITY_TITLE_RECHECK:
        selected = {args.batch: [
            row for row in routed["provisional_title_exclusion"]
            if SECURITY_TITLE.search(fold_title(row["title_tr"]))
        ]}
    elif args.batch == "entry_date_notice":
        selected = {args.batch: [
            row for records in routed.values() for row in records
            if args.batch in row["batch_signals"].split(";")
        ]}
    else:
        selected = {args.batch: routed[args.batch]} if args.batch else routed
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for records in selected.values():
            writer.writerows(sorted(records, key=lambda row: (row["rg_date"], row["source_url"])))
    for batch, records in selected.items():
        print(f"{batch}: {len(records):,}")
    print(f"Total: {sum(map(len, selected.values())):,} publications")


if __name__ == "__main__":
    main()
