#!/usr/bin/env python3
"""Run the release tests and committed-artifact validators."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from independent_coverage_review import FLAGS, SAMPLE, read_csv, read_responses, review_order


PROJECT_ROOT = Path(__file__).resolve().parents[1]
RELEASE_DIR = Path("data/final")
CORE = str(RELEASE_DIR / "tsiav_2010_2026.csv")
EXTENDED = str(RELEASE_DIR / "tsiav_2010_2026_extended.csv")
EXCEPTIONS = str(RELEASE_DIR / "scope_exceptions.csv")
COMMANDS = [
    [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"],
    [
        sys.executable,
        "scripts/06_deduplicate.py",
        "--start-year",
        "2017",
        "--end-year",
        "2017",
        "--groups",
        "tmp/groups_2017.csv",
        "--members",
        "tmp/members_2017.csv",
    ],
    [sys.executable, "scripts/10_validate_pilot.py"],
    [sys.executable, "scripts/13_validate_full_draft.py",
     "--draft", CORE, "--core", CORE, "--extended", EXTENDED, "--exceptions", EXCEPTIONS],
    [sys.executable, "scripts/14_build_validation_report.py", "--audit-candidate",
     "--core", CORE, "--extended", EXTENDED, "--exceptions", EXCEPTIONS],
]


def main() -> None:
    sample = review_order(read_csv(SAMPLE))
    responses = read_responses(
        sample, PROJECT_ROOT / "data/audit/independent_coverage_responses.csv"
    )
    if responses.keys() != sample.keys() or any(
        response[flag] not in {"yes", "no"}
        for response in responses.values()
        for flag in FLAGS
    ):
        raise ValueError("The independent coverage review must have two final answers per publication")
    print(f"Verified independent coverage responses for {len(responses)} publications", flush=True)

    with TemporaryDirectory() as directory:
        subprocess.run(
            [sys.executable, "scripts/build_audit_release_candidate.py", "--output-dir", directory],
            cwd=PROJECT_ROOT, check=True,
        )
        for relative_path in (CORE, EXTENDED, EXCEPTIONS):
            released = PROJECT_ROOT / relative_path
            if released.read_bytes() != (Path(directory) / released.name).read_bytes():
                raise ValueError(f"The audited build does not reproduce {relative_path}")

    for command in COMMANDS:
        subprocess.run(command, cwd=PROJECT_ROOT, check=True)


if __name__ == "__main__":
    main()
