"""Read selected low-text pages from a coverage extraction batch."""

from __future__ import annotations

import argparse
import csv
import json
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory


def recognize(source: Path, page: int, engine: str) -> tuple[str, str, str]:
    if engine == "windows":
        script = Path(__file__).with_name("windows_ocr_image.ps1").resolve()
        command = ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(script), "-ImagePath"]
    else:
        command = ["tesseract"]
    with TemporaryDirectory(prefix="tsiav-ocr-") as temporary:
        prefix = Path(temporary) / "page"
        render = subprocess.run(
            ["pdftoppm", "-f", str(page), "-l", str(page), "-singlefile", "-r", "145", "-png",
             str(source), str(prefix)],
            capture_output=True, encoding="utf-8", errors="replace",
        )
        image = prefix.with_suffix(".png")
        if render.returncode or not image.is_file():
            return "render_error", "", render.stderr.strip()
        command.append(str(image))
        if engine == "tesseract":
            command.extend(["stdout", "-l", "tur+eng"])
        result = subprocess.run(command, capture_output=True, encoding="utf-8-sig", errors="replace")
        if result.returncode:
            return "ocr_error", "", result.stderr.strip()
        text = result.stdout.strip()
        return ("ok" if text else "empty"), text, ""


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--extraction", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--through-page", type=int, default=4)
    parser.add_argument("--include-first-page", action="store_true",
                        help="Also read every PDF's opening page to check decisions with partial text layers.")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--engine", choices=("windows", "tesseract"),
                        default="windows" if shutil.which("powershell.exe") else "tesseract")
    args = parser.parse_args()
    if args.workers < 1 or args.through_page < 1:
        parser.error("Page and worker counts must be positive.")
    engine_program = "powershell.exe" if args.engine == "windows" else "tesseract"
    if not shutil.which("pdftoppm") or not shutil.which(engine_program):
        parser.error(f"pdftoppm and {engine_program} are required.")

    documents = json.loads(args.extraction.read_text(encoding="utf-8"))
    targets = []
    for document in documents:
        pages = set(document["pdf_pages_with_little_text"])
        if args.include_first_page and document["pdf_page_letter_counts"]:
            pages.add(1)
        targets.extend((document["source_url"], page, document["local_file"])
                       for page in sorted(pages) if page <= args.through_page)
    completed = {}
    fields = ["source_url", "page", "local_file", "status", "text", "error"]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    if args.output.is_file():
        with args.output.open(encoding="utf-8-sig", newline="") as handle:
            completed = {(row["source_url"], int(row["page"]), row["local_file"]): row
                         for row in csv.DictReader(handle) if row["status"] == "ok"}

    def read_page(target: tuple[str, int, str]) -> dict[str, str | int]:
        if target in completed:
            return completed[target]
        url, page, source = target
        status, text, error = recognize(Path(source), page, args.engine)
        return {"source_url": url, "page": page, "local_file": source,
                "status": status, "text": text, "error": error}

    temporary_output = args.output.with_suffix(".tmp")
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        with temporary_output.open("w", encoding="utf-8-sig", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=fields)
            writer.writeheader()
            for position, row in enumerate(pool.map(read_page, targets), 1):
                writer.writerow(row)
                if position % 40 == 0:
                    handle.flush()
                    print(f"OCR pages {position}/{len(targets)}", flush=True)
    temporary_output.replace(args.output)
    print(f"OCR recorded {len(targets)} pages in {args.output}", flush=True)


if __name__ == "__main__":
    main()
