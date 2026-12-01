"""Reconcile parliamentary approval laws with the local agreement candidate."""

from __future__ import annotations

import argparse
import re
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

from build_audit_release_candidate import AUDIT, EXTENDED, EXCEPTIONS, ROOT, read_csv, write_csv
from build_index_inventory import FIRST_DAY, fold_title


REVIEW_TERMS = re.compile(
    r"\b(?:asker\w*|savunma|guvenlik|jandarma\w*|polis\w*|kolluk|emniyet|subay|"
    r"silah\w*|kuvvet\w*|muhimmat|teror\w*|suc\w*|istihbarat|ev sahibi|"
    r"(?:stratejik|kapsamli) (?:ortaklik|is\s*birligi)|dostluk ve is\s*birligi|"
    r"cerceve is\s*birligi|yardimlasma|sinir\w*|ic\s*isleri|hudut\w*|gizli\w*|"
    r"harita\w*|lojistik|harp|tatbikat\w*|kurmay\w*|arama ve kurtarma)\b"
)
PRIOR_EXCLUSIONS = {
    "context_only", "excluded_civil", "excluded_domestic", "excluded_generic",
    "excluded_multilateral", "excluded_operation", "excluded_title",
}


def collect_law_rows(rows: list[dict[str, str]]) -> dict[str, list[dict[str, str]]]:
    index = defaultdict(list)
    for row in rows:
        if number := row["law_no"].strip():
            if not number.isdigit():
                raise ValueError(f"Expected one law number in {row['id']}: {number}")
            index[number].append(row)
    return index


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    coverage = ROOT / "tmp/coverage"
    parser.add_argument("--registry", type=Path, default=coverage / "tbmm_crosscheck_bundles.csv")
    parser.add_argument("--gazette-reviews", type=Path, default=coverage / "coverage_review_with_security_recheck.csv")
    parser.add_argument("--candidate-dir", type=Path, default=coverage / "release_candidate")
    parser.add_argument("--output", type=Path, default=coverage / "tbmm_candidate_reconciliation.csv")
    args = parser.parse_args()

    registry = read_csv(args.registry)
    by_number = {law["law_no"]: law for law in registry}
    if len(by_number) != len(registry):
        raise ValueError("Parliament register contains duplicate law numbers")
    included = collect_law_rows(read_csv(args.candidate_dir / EXTENDED))
    context = collect_law_rows([
        row for row in read_csv(args.candidate_dir / EXCEPTIONS) if row["scope_status"] == "context_only"
    ])
    prior = {row["source_url"]: row for row in read_csv(args.gazette_reviews)}
    manual_reviews = read_csv(AUDIT / "tbmm_candidate_law_reviews.csv")
    manual = {row["law_no"]: row for row in manual_reviews}
    if len(manual) != len(manual_reviews) or manual.keys() - by_number.keys():
        raise ValueError("Law review table repeats a law or refers to a law absent from the register")

    for number, rows in included.items():
        for row in rows:
            law_url = row["source_url"].split(";")[0].strip()
            publication_date = row["rg_date"].split(";")[0].strip()
            if number not in by_number and publication_date < FIRST_DAY.isoformat():
                print(f"Pre-window law {number} linked to {row['id']}: {law_url}")
                continue
            if number not in by_number:
                raise ValueError(f"Candidate law {number} absent from Parliament for {row['id']}")
            law = by_number[number]
            accepted = datetime.strptime(law["date_accepted"], "%d/%m/%Y").date().isoformat()
            if (law["is_treaty_approval"] != "True" or law_url not in law["gazette_queue_urls"].split(";")
                    or accepted > row["date_approved"]
                    or (row["channel"] == "law" and accepted != row["date_approved"])):
                raise ValueError(f"Candidate law metadata disagrees with Parliament for {row['id']}")

    report = []
    for law in registry:
        number = law["law_no"]
        title = " ".join(law["title_tbmm"].split())
        signals = list(dict.fromkeys(REVIEW_TERMS.findall(fold_title(title))))
        urls = law["gazette_queue_urls"].split(";")
        direct_reviews = [prior[url] for url in urls if url in prior and prior[url]["index_law_no"] == number
                          and prior[url]["disposition"] in PRIOR_EXCLUSIONS]
        approved = law["is_treaty_approval"] == "True"
        rows = included.get(number) or context.get(number, [])
        if number in included:
            disposition, reason, evidence = "linked_agreement", "Matches candidate law number and publication.", law["gazette_queue_urls"]
        elif number in context:
            disposition, reason, evidence = "linked_context", rows[0]["scope_reason"], rows[0]["source_url"]
        elif number in manual:
            review = manual[number]
            disposition, reason = review["disposition"], review["reason"]
            evidence = review["evidence_url"] or law["tbmm_url"]
        elif approved and signals and len(direct_reviews) == 1:
            review = direct_reviews[0]
            disposition = review["disposition"]
            reason = review["reason"]
            evidence = review["evidence_locator"]
            if not evidence.startswith("https://"):
                evidence = review["source_url"]
        elif approved and signals:
            disposition, reason, evidence = "review_prioritized", "Approval wording and a review term in the registry title.", law["tbmm_url"]
        elif approved:
            disposition, reason, evidence = "approval_title_without_review_term", "Registry title screening only.", law["tbmm_url"]
        else:
            disposition, reason, evidence = "other_registry_title", "Treaty-approval formula absent from the title.", law["tbmm_url"]
        report.append({
            **law, "title_tbmm": title, "candidate_ids": ";".join(row["id"] for row in rows),
            "review_terms": ";".join(signals), "disposition": disposition,
            "reason": reason, "evidence_url": evidence,
        })

    args.output.parent.mkdir(parents=True, exist_ok=True)
    write_csv(args.output, report, list(report[0]))
    print(f"Compared {len(report)} registry laws and {len(included)} candidate law numbers")
    for disposition, count in sorted(Counter(row["disposition"] for row in report).items()):
        print(f"{disposition}: {count}")


if __name__ == "__main__":
    main()
