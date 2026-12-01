"""Build a local release candidate from v1.0.1 and verified audit tables."""

from __future__ import annotations

import argparse
import csv
import subprocess
from collections import Counter
from datetime import date
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
AUDIT = DATA / "audit"
CORE = "tsiav_2010_2026.csv"
EXTENDED = "tsiav_2010_2026_extended.csv"
EXCEPTIONS = "scope_exceptions.csv"
BASELINE_COMMIT = "c6d2908c18f7928401d5a223f90456ca1fe4358d"  # v1.0.1


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as source:
        return list(csv.DictReader(source))


def read_baseline(relative_path: str) -> list[dict[str, str]]:
    try:
        result = subprocess.run(
            ["git", "show", f"{BASELINE_COMMIT}:{relative_path}"],
            cwd=ROOT,
            capture_output=True,
            check=True,
        )
    except (FileNotFoundError, subprocess.CalledProcessError) as error:
        raise ValueError(f"Cannot read {relative_path} from v1.0.1. Use a Git checkout with the v1.0.1 history.") from error
    return list(csv.DictReader(StringIO(result.stdout.decode("utf-8-sig"), newline="")))


def add_note(row: dict[str, str], note: str) -> None:
    row["notes"] = " ".join(part for part in (row["notes"], note) if part)


def fail_if(condition: bool, message: str) -> None:
    if condition:
        raise ValueError(message)


def update_released_rows(rows: dict[str, dict[str, str]]) -> None:
    for evidence in read_csv(AUDIT / "signature_date_corrections.csv"):
        row = rows[evidence["agreement_id"]]
        fail_if(row["date_signed"] != evidence["v1_0_1_date_signed"], f"Signing date changed for {row['id']}")
        dates = evidence["first_signature_date"], evidence["last_signature_date"]
        fail_if(date.fromisoformat(dates[0]) > date.fromisoformat(dates[1]), f"Invalid signature order for {row['id']}")
        row["date_signed"] = dates[1]
        add_note(row, f"Audit verified both signature dates, {dates[0]} and {dates[1]}.")

    for evidence in read_csv(AUDIT / "missing_approval_sources_v1_0_1.csv"):
        row = rows[evidence["agreement_id"]]
        fail_if(
            row["channel"] != "law" or row["decision_no"] or row["law_no"] != evidence["law_no"]
            or not row["partner"].endswith(f" ({evidence['partner_code']})"),
            f"Approval source does not match the base row {row['id']}",
        )
        row["channel"] = "both"
        row["decision_no"] = evidence["decision_no"]
        row["date_approved"] = evidence["decision_date"]
        for field in ("rg_date", "rg_issue", "source_url"):
            row[field] += ";" + evidence[field]

    for evidence in read_csv(AUDIT / "missing_law_sources_v1_0_1.csv"):
        row = rows[evidence["agreement_id"]]
        fail_if(
            row["channel"] != "decision" or row["law_no"]
            or row["decision_no"] != evidence["decision_no"]
            or row["source_url"] != evidence["decision_source_url"]
            or row["date_signed"] != evidence["date_signed"]
            or not row["partner"].endswith(f" ({evidence['partner_code']})"),
            f"Law source does not match the base row {row['id']}",
        )
        law_date = date.fromisoformat(evidence["law_date"])
        law_publication = date.fromisoformat(evidence["rg_date"])
        fail_if(
            not date.fromisoformat(row["date_signed"]) <= law_date <= law_publication
            or law_date > date.fromisoformat(row["date_approved"]),
            f"Law dates disagree with the approval chronology for {row['id']}",
        )
        row["channel"] = "both"
        row["law_no"] = evidence["law_no"]
        for field in ("rg_date", "rg_issue", "source_url"):
            row[field] = evidence[field] + ";" + row[field]

    for evidence in read_csv(AUDIT / "entry_into_force_evidence.csv"):
        row = rows[evidence["agreement_id"]]
        fail_if(
            row["date_signed"] != evidence["date_signed"]
            or not row["partner"].endswith(f" ({evidence['partner_code']})"),
            f"Entry-into-force record does not match the base row {row['id']}",
        )
        fail_if(bool(row["date_in_force"]), f"Duplicate or already populated entry date for {row['id']}")
        row["date_in_force"] = evidence["date_in_force"]


def add_omissions(rows: dict[str, dict[str, str]], fields: list[str]) -> None:
    coded = read_csv(AUDIT / "coded_omissions_v1_0_1.csv")
    references = read_csv(AUDIT / "known_omissions_v1_0_1.csv")
    expected = Counter((r["partner_code"], r["approval_reference"], r["source_url"]) for r in references)
    actual = Counter(
        (r["partner"][-4:-1], r["audit_approval_reference"], r["audit_source_url"]) for r in coded
    )
    fail_if(actual != expected, "Coded omissions differ from the audit control list")
    effective_evidence = read_csv(AUDIT / "entry_into_force_omissions.csv")
    effective_expected = {
        (r["partner_code"], r["approval_reference"], r["approval_source_url"], r["date_signed"]): r["date_in_force"]
        for r in effective_evidence
    }
    effective_actual = {
        (r["partner"][-4:-1], r["audit_approval_reference"], r["audit_source_url"], r["date_signed"]): r["date_in_force"]
        for r in coded if r["date_in_force"]
    }
    fail_if(effective_actual != effective_expected, "Coded omission dates differ from the audit evidence")

    baseline = list(rows.values())
    for row in coded:
        fail_if(row["id"] in rows, f"Duplicate agreement ID {row['id']}")
        fail_if(
            row["core_sample"] != "true" or row["scope_status"] != "confirmed_in"
            or not row["signature_evidence_url"] or not row["instrument_evidence_url"],
            f"Missing scope or source evidence for {row['id']}",
        )
        for base in baseline:
            if base["partner"] != row["partner"]:
                continue
            common_title_date = (
                base["title_tr"].casefold() == row["title_tr"].casefold()
                and base["date_signed"] == row["date_signed"]
            )
            shared_decision = bool(
                row["decision_no"] and row["decision_no"] in base["decision_no"].split(";")
                and set(row["source_url"].split(";")) & set(base["source_url"].split(";"))
            )
            fail_if(
                common_title_date or shared_decision,
                f"Check possible duplicate {row['id']} and {base['id']}",
            )
        rows[row["id"]] = {field: row[field] for field in fields}


def add_extended_instruments(
    rows: dict[str, dict[str, str]], fields: list[str]
) -> list[dict[str, str]]:
    coded_instruments = read_csv(AUDIT / "coded_extended_instruments.csv")
    review_tables = (
        "coverage_bundle_and_notes_decisions.csv",
        "coverage_bundle_laws.csv",
        "coverage_cooperation_decisions.csv",
        "coverage_grant_bundle_instruments.csv",
        "coverage_grant_decisions.csv",
        "coverage_other_source_decisions.csv",
        "coverage_security_title_recheck.csv",
        "pilot_publication_decisions.csv",
    )
    reviewed_sources = {
        record["source_url"]
        for table in review_tables for record in read_csv(AUDIT / table)
        if record["disposition"] == "extended_candidate"
    }
    coded_sources = {url for record in coded_instruments for url in record["source_url"].split(";")}
    uncovered = reviewed_sources - coded_sources
    fail_if(bool(uncovered), f"Extended audit sources without a coded instrument: {sorted(uncovered)}")

    exceptions = read_baseline(f"data/interim/{EXCEPTIONS}")
    exceptions = [rows.get(row["id"], row) for row in exceptions]
    seen_ids = set(rows) | {row["id"] for row in exceptions}
    for coded in coded_instruments:
        row_id = coded["id"]
        fail_if(row_id in seen_ids, f"Duplicate scope ID {row_id}")
        seen_ids.add(row_id)
        status = coded["scope_status"]
        fail_if(
            status not in {"extended_only", "context_only"}
            or coded["core_sample"] != "false" or not coded["scope_evidence_url"]
            or not coded["signature_evidence_url"],
            f"Invalid scope or missing source evidence for {row_id}",
        )
        fail_if(
            bool(coded["date_in_force"]) != bool(coded["entry_evidence_url"])
            or bool(coded["date_in_force"]) != bool(coded["entry_evidence_locator"]),
            f"Entry into force and its evidence disagree for {row_id}",
        )
        row = {field: coded[field] for field in fields}
        if status == "extended_only":
            fail_if(row["status"] != "included", f"Extended instrument lacks inclusion status for {row_id}")
            rows[row_id] = row
        exceptions.append(row)
    return exceptions


def write_csv(path: Path, rows: list[dict[str, str]], fields: list[str]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=ROOT / "tmp/coverage/release_candidate")
    args = parser.parse_args()

    published_core = read_baseline(f"data/final/{CORE}")
    published_extended = read_baseline(f"data/final/{EXTENDED}")
    fields = list(published_extended[0])
    rows = {row["id"]: row for row in published_extended}
    fail_if(len(rows) != len(published_extended), "Duplicate IDs in the base extended file")
    base_core_ids = {row["id"] for row in published_core}
    fail_if(
        {row["id"] for row in published_extended if row["core_sample"] == "true"} != base_core_ids
        or any(rows.get(row["id"]) != row for row in published_core),
        "The published core and extended rows do not agree",
    )
    update_released_rows(rows)
    add_omissions(rows, fields)
    exceptions = add_extended_instruments(rows, fields)
    for row in rows.values():
        signed, effective = row["date_signed"], row["date_in_force"]
        if effective:
            fail_if(
                not signed or date.fromisoformat(effective) < date.fromisoformat(signed),
                f"Entry into force precedes the verified signature for {row['id']}",
            )
    extended = list(rows.values())
    core = [row for row in extended if row["core_sample"] == "true"]

    directory = args.output_dir.resolve()
    fail_if(directory == (DATA / "final").resolve(), "Choose an output directory for the release candidate")
    directory.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=directory) as temp:
        staging = Path(temp)
        write_csv(staging / CORE, core, fields)
        write_csv(staging / EXTENDED, extended, fields)
        write_csv(staging / EXCEPTIONS, exceptions, fields)
        for name in (CORE, EXTENDED, EXCEPTIONS):
            (staging / name).replace(directory / name)
    print(f"Core candidate: {len(core)} rows, {sum(bool(row['date_in_force']) for row in core)} effective dates")
    print(f"Extended candidate: {len(extended)} rows, {sum(bool(row['date_in_force']) for row in extended)} effective dates")


if __name__ == "__main__":
    main()
