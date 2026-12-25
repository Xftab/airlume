"""The 25 Dec rerun of Paper 1: the data cut, the draft check and the figure inputs."""
import subprocess

import pytest

from airlume.pipeline import archive
from scripts import paper1_check_draft_2026_12_25 as C
from scripts import paper1_rerun_2026_12_25 as RR
from scripts import portal_revisions_2026_12_17 as PV


def _has_cut() -> bool:
    return subprocess.run(["git", "cat-file", "-e", f"{RR.CUT}^{{commit}}"], cwd=RR.ROOT,
                          capture_output=True).returncode == 0


def test_one_decimal_is_half_up():
    assert C.one_dp(11.95) == "12.0"
    assert C.one_dp(6.27) == "6.3"


def test_missing_lists_only_absent_phrases():
    assert C.missing("526 of 526 hours", ["526 of 526", "514 of 514"]) == ["514 of 514"]


@pytest.mark.skipif(not _has_cut(), reason="the cut commit is not in this clone (shallow checkout)")
def test_at_cut_reads_the_commit_and_restores_everything():
    before = (archive.ARCHIVE, PV._history, RR.R.CUT)
    with RR.at_cut():
        assert archive.ARCHIVE != before[0]
        last = archive.load_lahore_readings().ts.max()
        assert str(last) == "2026-12-24 22:00:00+00:00"
    assert (archive.ARCHIVE, PV._history, RR.R.CUT) == before


@pytest.mark.skipif(not (C.EVAL / f"paper1_numbers_{C.TAG}.json").exists(),
                    reason="data/eval is not committed; run scripts/paper1_rerun_2026_12_25.py first")
def test_draft_matches_the_result_files():
    assert C.missing(C.DRAFT.read_text(encoding="utf-8"), C.expected(C.load())) == []
