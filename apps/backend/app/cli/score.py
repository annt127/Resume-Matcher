"""Score every CV in my-files/cv against every job ad in my-files/job-ads.

Run from the repository root with ``npm run score`` (or, from
``apps/backend``, ``uv run python -m app.cli.score``). No API key needed.

Prints a ranked table and writes one plain-language report per job ad to
my-files/results/. Those files are gitignored and never leave the computer.
"""

from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path

from app.services.keyword_score import ScoreResult, score_cv

REPO_ROOT = Path(__file__).resolve().parents[4]
DEFAULT_FOLDER = REPO_ROOT / "my-files"
READABLE = {".pdf", ".docx", ".md", ".txt"}


def read_document(path: Path) -> str:
    """Return the text of a PDF, Word, Markdown or plain-text file."""
    if path.suffix.lower() in {".md", ".txt"}:
        return path.read_text(encoding="utf-8", errors="replace")
    from markitdown import MarkItDown

    return MarkItDown().convert(str(path)).text_content


def find_files(folder: Path) -> list[Path]:
    """List readable files in a folder, ignoring hidden files."""
    if not folder.is_dir():
        return []
    return sorted(
        p
        for p in folder.iterdir()
        if p.is_file() and p.suffix.lower() in READABLE and not p.name.startswith(".")
    )


def render_report(cv: Path, job: Path, result: ScoreResult) -> str:
    """Build the Markdown report for one CV and one job ad."""
    lines = [
        f"# {job.stem}",
        "",
        f"- **CV:** {cv.name}",
        f"- **Job ad:** {job.name}",
        f"- **Checked:** {date.today().isoformat()}",
        f"- **Score:** {result.score} / 100 ({result.band})",
        "",
        "The score is the share of the job ad's key words and phrases that already",
        "appear in your CV. Sector phrases (like *lived experience* or *trauma",
        "informed*) count double. It is a guide, not what an employer will see.",
        "",
        "## Missing from your CV",
        "",
    ]
    if result.missing:
        lines += [
            "Only add a word if it is true for you. Use the job ad's exact wording",
            "where it honestly fits your experience.",
            "",
            "| Keyword | Times in ad | Sector phrase |",
            "|---|---|---|",
        ]
        lines += [
            f"| {k.text} | {k.mentions} | {'yes' if k.sector else ''} |"
            for k in result.missing
        ]
    else:
        lines.append("Nothing. Every key word from the job ad is already in your CV.")
    lines += ["", "## Already in your CV", ""]
    lines.append(", ".join(k.text for k in result.matched) or "None yet.")
    lines.append("")
    return "\n".join(lines)


def _slug(text: str) -> str:
    keep = "".join(c if c.isalnum() else "-" for c in text.lower())
    return "-".join(part for part in keep.split("-") if part)[:60]


def main(argv: list[str] | None = None) -> int:
    """Entry point. Returns a shell exit code."""
    parser = argparse.ArgumentParser(
        description="Score your CV against job ads (offline, no API key)."
    )
    parser.add_argument(
        "--folder",
        type=Path,
        default=DEFAULT_FOLDER,
        help="Folder holding cv/, job-ads/ and results/ (default: my-files)",
    )
    parser.add_argument(
        "--top", type=int, default=10, help="Missing keywords to print per job (default 10)"
    )
    args = parser.parse_args(argv)

    cv_dir = args.folder / "cv"
    jobs_dir = args.folder / "job-ads"
    out_dir = args.folder / "results"
    cvs = find_files(cv_dir)
    jobs = find_files(jobs_dir)
    if not cvs or not jobs:
        print(
            f"Put your CV in {cv_dir} and at least one job ad in {jobs_dir}\n"
            "(PDF, Word .docx, .md or .txt), then run this again."
        )
        return 0

    out_dir.mkdir(parents=True, exist_ok=True)
    for cv in cvs:
        cv_text = read_document(cv)
        rows: list[tuple[int, Path, ScoreResult]] = []
        for job in jobs:
            result = score_cv(cv_text, read_document(job))
            rows.append((result.score, job, result))
            report = out_dir / f"{_slug(cv.stem)}--{_slug(job.stem)}.md"
            report.write_text(render_report(cv, job, result), encoding="utf-8")

        print(f"\nCV: {cv.name}\n")
        for score, job, result in sorted(rows, key=lambda r: -r[0]):
            print(f"  {score:>3}/100  {result.band:<12}  {job.name}")
            missing = ", ".join(k.text for k in result.missing[: args.top])
            if missing:
                print(f"           missing: {missing}")
    print(f"\nFull reports saved in {out_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
