"""Prepare a blinded coverage review and summarize returned decisions."""

from __future__ import annotations

import argparse
import csv
from collections import Counter, defaultdict
from hashlib import sha256
from io import StringIO
from math import log
from pathlib import Path
from urllib.parse import urlsplit
from zipfile import ZipFile

from build_index_inventory import ROOT
from screen_coverage_pilot import read_csv


AUDIT = ROOT / "data/audit"
SAMPLE = AUDIT / "independent_exclusion_sample.csv"
REVIEWER_GUIDE = ROOT / "docs/independent_coverage_reviewer_uz.md"
ORDER_SEED = "tsiav-independent-exclusion-review-v1"
FLAGS = ("core", "extended_only")
ANSWERS = {"yes", "no", "unclear"}
PUBLIC_FIELDS = ("review_id", "rg_date", "title_tr", "source_url", "official_annex_urls")
RESPONSE_FIELDS = (*FLAGS, "evidence_url", "evidence_locator", "reason")


def review_order(sample: list[dict[str, str]]) -> dict[str, dict[str, str]]:
    if len({row["source_url"] for row in sample}) != len(sample) or not sample:
        raise ValueError("The frozen sample must contain unique publication URLs")
    ordered = sorted(sample, key=lambda row: sha256(f"{ORDER_SEED}\n{row['source_url']}".encode()).digest())
    return {f"R{position:03}": row for position, row in enumerate(ordered, 1)}


def create_packet(sample: list[dict[str, str]], output: Path) -> None:
    content = StringIO(newline="")
    writer = csv.DictWriter(content, fieldnames=(*PUBLIC_FIELDS, *RESPONSE_FIELDS), lineterminator="\n")
    writer.writeheader()
    for review_id, row in review_order(sample).items():
        writer.writerow({"review_id": review_id, **{key: row[key] for key in PUBLIC_FIELDS[1:]}})
    output.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(output, "x") as packet:
        packet.writestr("review.csv", content.getvalue().encode("utf-8-sig"))
        packet.writestr("README.md", REVIEWER_GUIDE.read_bytes())


def read_responses(
    reviews: dict[str, dict[str, str]], path: Path
) -> dict[str, dict[str, str]]:
    responses = {}
    with path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        required = {"review_id", "source_url", *RESPONSE_FIELDS}
        if not required.issubset(reader.fieldnames or ()):
            raise ValueError(f"Missing review columns: {sorted(required - set(reader.fieldnames or ()))}")
        for row in reader:
            if None in row or any(row[key] is None for key in required):
                raise ValueError(f"Malformed review CSV row {reader.line_num}")
            review_id = row["review_id"].strip()
            if review_id in responses or review_id not in reviews:
                raise ValueError(f"Unexpected or repeated review ID: {review_id}")
            if row["source_url"].strip() != reviews[review_id]["source_url"]:
                raise ValueError(f"Publication URL differs from the frozen sample: {review_id}")
            answers = {flag: row[flag].strip().lower() for flag in FLAGS}
            if not set(answers.values()).issubset(ANSWERS | {""}):
                raise ValueError(f"Unknown review response for {review_id}")
            if any(answers.values()):
                source_url = urlsplit(row["evidence_url"].strip())
                if source_url.scheme not in {"http", "https"} or not source_url.hostname:
                    raise ValueError(f"Missing evidence URL for {review_id}")
                if not row["evidence_locator"].strip() or not row["reason"].strip():
                    raise ValueError(f"Missing evidence locator or reason for {review_id}")
            responses[review_id] = {**{key: row[key].strip() for key in RESPONSE_FIELDS}, **answers}
    return responses


def count_upper_bound(strata: list[tuple[int, int, int]], tail_alpha: float) -> int:
    """Bound the population count from (population, sample size, hits) by stratum."""
    census_hits = sum(hits for population, size, hits in strata if size == population)
    sampled = [(population, size, hits) for population, size, hits in strata if size < population]
    if not sampled:
        return census_hits

    observed = sum(hits for _, _, hits in sampled)
    feasible_max = sum(population - size + hits for population, size, hits in sampled)
    min_fraction = min(size / population for population, size, _ in sampled)
    log_alpha = log(tail_alpha)
    # Hoeffding's comparison to sampling with replacement gives a Chernoff
    # lower-tail bound. The smallest sampling fraction bounds the expected hits
    # from below regardless of how the unseen hits are spread across strata.
    for count in range(feasible_max, observed - 1, -1):
        min_mean = count * min_fraction
        if min_mean <= observed:
            return census_hits + count
        log_bound = observed - min_mean
        if observed:
            log_bound += observed * log(min_mean / observed)
        if log_bound >= log_alpha:
            return census_hits + count
    raise RuntimeError("No feasible population count for the observed hits")


def summarize(sample: list[dict[str, str]], response_file: Path) -> None:
    reviews = review_order(sample)
    responses = read_responses(reviews, response_file)
    groups = defaultdict(list)
    for review_id, source in reviews.items():
        stratum = source["sample_id"].rsplit("-", 1)[0]
        groups[stratum].append((int(source["population_size"]), responses.get(review_id, {})))

    total_population = 0
    weighted_candidates = Counter()
    totals = {flag: Counter() for flag in FLAGS}
    stratum_results = []
    print("Stratum           Population  Sample  Core yes/no/unclear/blank  Extended-only yes/no/unclear/blank")
    for stratum, rows in sorted(groups.items()):
        sizes = {size for size, _ in rows}
        if len(sizes) != 1 or next(iter(sizes)) < len(rows):
            raise ValueError(f"Invalid population size for {stratum}")
        population = sizes.pop()
        total_population += population
        counts = {flag: Counter(answers.get(flag) or "blank" for _, answers in rows) for flag in FLAGS}
        stratum_results.append((population, len(rows), counts))
        parts = []
        for flag, count in counts.items():
            totals[flag].update(count)
            weighted_candidates[flag] += population * count["yes"] / len(rows)
            parts.append("/".join(str(count[value]) for value in ("yes", "no", "unclear", "blank")))
        print(f"{stratum:21} {population:5} {len(rows):7} {parts[0]:>22} {parts[1]:>28}")

    print(f"\n{len(sample)} sampled publications of {total_population} in the exclusion frame.")
    for flag, counts in totals.items():
        if counts["unclear"] or counts["blank"]:
            print(f"{flag}: {counts['unclear']} unclear and {counts['blank']} blank. Weighted estimate pending.")
        else:
            share = weighted_candidates[flag] / total_population
            yes_strata = [
                (population, size, counts_by_flag[flag]["yes"])
                for population, size, counts_by_flag in stratum_results
            ]
            no_strata = [(population, size, size - yes) for population, size, yes in yes_strata]
            upper = count_upper_bound(yes_strata, 0.025)
            lower = total_population - count_upper_bound(no_strata, 0.025)
            print(
                f"{flag}: {counts['yes']} candidate publications in the sample. Weighted share {share:.2%}. "
                f"Conservative 95% interval for this flag "
                f"{lower / total_population:.2%} to {upper / total_population:.2%} "
                f"({lower} to {upper} publications out of {total_population})."
            )

    followup = []
    for review_id, row in reviews.items():
        response = responses.get(review_id, {})
        decisions = [f"{flag}={response[flag]}" for flag in FLAGS if response.get(flag) in {"yes", "unclear"}]
        if decisions:
            followup.append((review_id, row, decisions, response))
    if followup:
        print("\nPublications to reconcile against the source and release candidate:")
        for review_id, row, decisions, response in followup:
            print(f"{review_id} {row['sample_id']} {', '.join(decisions)} {row['source_url']}")
            print(f"  {response['evidence_url']} | {response['evidence_locator']} | {response['reason']}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sample", type=Path, default=SAMPLE)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--packet", type=Path, help="Write a new blinded review ZIP")
    action.add_argument("--responses", type=Path, help="Summarize decisions returned in review.csv")
    args = parser.parse_args()
    sample = read_csv(args.sample)
    if args.packet:
        create_packet(sample, args.packet)
        print(f"Blinded review packet for {len(sample)} publications: {args.packet}")
    else:
        summarize(sample, args.responses)


if __name__ == "__main__":
    main()
