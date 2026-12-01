"""Document the changes from v1.0.1 to the local audit release candidate."""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from pathlib import Path

from build_audit_release_candidate import (
    AUDIT,
    CORE,
    EXTENDED,
    ROOT,
    add_extended_instruments,
    add_omissions,
    read_baseline,
    read_csv,
    update_released_rows,
    write_csv,
)


def page_link(url: str, page: str) -> str:
    return f"{url}#page={page}" if page else url


def agreement_changes(
    candidate: dict[str, dict[str, str]],
    published: dict[str, dict[str, str]],
) -> list[dict[str, str]]:
    signature = {row["agreement_id"]: row for row in read_csv(AUDIT / "signature_date_corrections.csv")}
    approvals = {row["agreement_id"]: row for row in read_csv(AUDIT / "missing_approval_sources_v1_0_1.csv")}
    laws = {row["agreement_id"]: row for row in read_csv(AUDIT / "missing_law_sources_v1_0_1.csv")}
    dates = {row["agreement_id"]: row for row in read_csv(AUDIT / "entry_into_force_evidence.csv")}
    additions = {}
    for filename in ("coded_omissions_v1_0_1.csv", "coded_extended_instruments.csv"):
        for row in read_csv(AUDIT / filename):
            if row["status"] == "included":
                additions[row["id"]] = (filename, row)

    changes = []
    for row_id, row in candidate.items():
        common = {
            "agreement_id": row_id,
            "layer": "core" if row["core_sample"] == "true" else "extended_only",
            "partner": row["partner"],
            "type": row["type"],
            "title_tr": row["title_tr"],
            "date_signed": row["date_signed"],
            "date_approved": row["date_approved"],
            "approval_sources": row["source_url"],
        }
        events = []
        if row_id in additions:
            filename, proof = additions[row_id]
            events.append((
                "instrument_added", "", row["scope_status"], filename,
                proof.get("instrument_evidence_url") or proof["scope_evidence_url"],
                proof["signature_evidence_url"], "",
            ))
            if row["date_in_force"]:
                events.append((
                    "entry_date_verified", "", row["date_in_force"], filename,
                    proof["entry_evidence_url"], "",
                    proof.get("entry_evidence_locator") or proof.get("entry_evidence_row", ""),
                ))
        else:
            old = published[row_id]
            if row_id in signature:
                proof = signature[row_id]
                events.append((
                    "signing_date_corrected", old["date_signed"], row["date_signed"],
                    "signature_date_corrections.csv", page_link(proof["source_url"], proof["pdf_page"]), "", "",
                ))
            if row_id in approvals:
                proof = approvals[row_id]
                events.append((
                    "executive_approval_recovered", old["date_approved"], row["date_approved"],
                    "missing_approval_sources_v1_0_1.csv", page_link(proof["source_url"], proof["pdf_page"]),
                    "", proof["decision_no"],
                ))
            if row_id in laws:
                proof = laws[row_id]
                events.append((
                    "parliamentary_approval_recovered", old["law_no"], row["law_no"],
                    "missing_law_sources_v1_0_1.csv", proof["source_url"], "", proof["law_no"],
                ))
            if row_id in dates:
                proof = dates[row_id]
                events.append((
                    "entry_date_verified", old["date_in_force"], row["date_in_force"],
                    "entry_into_force_evidence.csv", page_link(proof["source_url"], proof["pdf_page"]),
                    "", proof["annex_row"],
                ))

        for event, before, after, table, evidence_url, signature_url, locator in events:
            if not evidence_url:
                raise ValueError(f"No evidence URL for {row_id} ({event})")
            changes.append({
                **common,
                "event": event,
                "previous": before,
                "candidate": after,
                "audit_table": table,
                "evidence_url": evidence_url,
                "signature_evidence_url": signature_url,
                "evidence_locator": locator,
            })
    return changes


def count_changes(
    published: list[dict[str, str]], candidate: list[dict[str, str]], layer: str
) -> list[dict[str, str]]:
    dimensions = {
        "signature_year": lambda row: row["date_signed"][:4] or "undated",
        "approval_year": lambda row: row["date_approved"][:4],
        "partner": lambda row: row["partner"],
        "type": lambda row: row["type"],
    }
    changes = []
    for dimension, key in dimensions.items():
        old_counts = Counter(map(key, published))
        new_counts = Counter(map(key, candidate))
        for value in sorted(old_counts.keys() | new_counts.keys()):
            changes.append({
                "layer": layer,
                "dimension": dimension,
                "value": value,
                "published": str(old_counts[value]),
                "candidate": str(new_counts[value]),
                "delta": str(new_counts[value] - old_counts[value]),
            })
    return changes


def shared_sources(candidate: list[dict[str, str]]) -> list[dict[str, str]]:
    by_source = defaultdict(list)
    for row in candidate:
        for url in dict.fromkeys(url.strip() for url in row["source_url"].split(";")):
            by_source[url].append(row)
    return [
        {
            "source_url": url,
            "agreement_id": row["id"],
            "partner": row["partner"],
            "law_no": row["law_no"],
            "decision_no": row["decision_no"],
            "date_signed": row["date_signed"],
            "title_tr": row["title_tr"],
        }
        for url, rows in sorted(by_source.items()) if len(rows) > 1
        for row in rows
    ]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate-dir", type=Path, default=ROOT / "tmp/coverage/release_candidate")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "tmp/coverage/release_candidate_changes")
    args = parser.parse_args()

    old_extended = read_baseline(f"data/final/{EXTENDED}")
    old_core = read_baseline(f"data/final/{CORE}")
    extended = read_csv(args.candidate_dir / EXTENDED)
    core = read_csv(args.candidate_dir / CORE)
    published = {row["id"]: row for row in old_extended}
    candidate = {row["id"]: row for row in extended}

    # Reproduce the expected changes directly from the audit tables.
    expected = {row_id: row.copy() for row_id, row in published.items()}
    fields = list(old_extended[0])
    update_released_rows(expected)
    add_omissions(expected, fields)
    add_extended_instruments(expected, fields)
    if len(extended) != len(candidate) or candidate != expected:
        differences = sorted(row_id for row_id in expected.keys() | candidate.keys()
                             if expected.get(row_id) != candidate.get(row_id))
        raise ValueError(f"Candidate disagrees with audit tables or repeats an ID: {differences}")
    if core != [row for row in extended if row["core_sample"] == "true"]:
        raise ValueError("Candidate core file differs from its rows in the extended file")

    events = agreement_changes(candidate, published)
    counts = count_changes(old_core, core, "core") + count_changes(old_extended, extended, "extended")
    shared = shared_sources(extended)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    write_csv(args.output_dir / "agreement_changes.csv", events, list(events[0]))
    write_csv(args.output_dir / "count_changes.csv", counts, list(counts[0]))
    write_csv(args.output_dir / "shared_approval_sources.csv", shared, list(shared[0]))
    print(f"{len(events)} documented events across {len({row['agreement_id'] for row in events})} agreements")
    print(f"{len({row['source_url'] for row in shared})} shared approval sources")


if __name__ == "__main__":
    main()
