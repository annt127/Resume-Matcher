"""Tests for the offline CV-vs-job-ad keyword scorer."""

from pathlib import Path

from app.cli.score import main
from app.services.keyword_score import extract_keywords, normalise, score_cv, stem

FIXTURES = Path(__file__).parent / "fixtures"


def test_normalise_unifies_spelling_and_hyphens() -> None:
    assert normalise("Person-Centered Organization") == "person centred organisation"


def test_stem_merges_simple_endings() -> None:
    assert stem("supporting") == stem("supported") == stem("supports") == "support"


def test_sector_phrases_found_and_weighted() -> None:
    job = (FIXTURES / "dummy_job_ad.txt").read_text()
    texts = {k.text for k in extract_keywords(job) if k.sector}
    assert {"lived experience", "trauma informed", "ndis appeals"} <= texts


def test_score_reports_matches_and_gaps() -> None:
    cv = (FIXTURES / "dummy_cv.md").read_text()
    job = (FIXTURES / "dummy_job_ad.txt").read_text()
    result = score_cv(cv, job)
    matched = {k.text for k in result.matched}
    missing = {k.text for k in result.missing}
    assert {"lived experience", "trauma informed", "peer support"} <= matched
    assert {"systemic advocacy", "police check"} <= missing
    assert 0 < result.score < 100


def test_identical_text_scores_100() -> None:
    job = (FIXTURES / "dummy_job_ad.txt").read_text()
    assert score_cv(job, job).score == 100


def test_cli_writes_reports(tmp_path: Path) -> None:
    for sub in ("cv", "job-ads"):
        (tmp_path / sub).mkdir()
    (tmp_path / "cv" / "cv.md").write_text((FIXTURES / "dummy_cv.md").read_text())
    (tmp_path / "job-ads" / "peer.txt").write_text(
        (FIXTURES / "dummy_job_ad.txt").read_text()
    )
    assert main(["--folder", str(tmp_path)]) == 0
    assert (tmp_path / "results" / "cv--peer.md").exists()


def test_cli_explains_empty_folder(tmp_path: Path, capsys) -> None:
    assert main(["--folder", str(tmp_path)]) == 0
    assert "Put your CV in" in capsys.readouterr().out
    assert not (tmp_path / "results").exists()
