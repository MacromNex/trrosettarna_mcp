"""Regression tests for secondary-structure parsing (BUG-F).

Covers the DBN header (">query") that previously crashed ss2mat() with
IndexError, plus dot-bracket / CT / SPOT-RNA parsing contracts.
"""
import numpy as np
import pytest
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from lib.utils import ss2mat, parse_secondary_structure  # noqa: E402

DATA = Path(__file__).resolve().parent.parent / "examples" / "data"


def test_ss2mat_basic():
    m = ss2mat("(..)")
    assert m.shape == (4, 4)
    assert m[0, 3] == 1 and m[3, 0] == 1


def test_ss2mat_unmatched_closer_raises_valueerror():
    with pytest.raises(ValueError):
        ss2mat("...)")


def test_ss2mat_unmatched_opener_raises_valueerror():
    with pytest.raises(ValueError):
        ss2mat("(((")


def test_parse_dbn_with_gt_header(tmp_path):
    f = tmp_path / "with_header.dbn"
    f.write_text(">query\nACGU\n(..)\n")
    m = parse_secondary_structure(f, "dot_bracket")
    assert m.shape == (4, 4)
    assert m[0, 3] == 1


def test_parse_dbn_without_header(tmp_path):
    f = tmp_path / "plain.dbn"
    f.write_text("ACGU\n(..)\n")
    m = parse_secondary_structure(f, "dot_bracket")
    assert m.shape == (4, 4)


def test_parse_real_seq_dbn():
    m = parse_secondary_structure(DATA / "seq.dbn", "dot_bracket", expected_length=49)
    assert m.shape == (49, 49)


def test_parse_real_seq_fixed_dbn():
    m = parse_secondary_structure(DATA / "seq_fixed.dbn", "dot_bracket", expected_length=49)
    assert m.shape == (49, 49)


def test_parse_ct():
    m = parse_secondary_structure(DATA / "seq.ct", "ct", expected_length=49)
    assert m.shape == (49, 49)


def test_parse_spot_prob():
    m = parse_secondary_structure(DATA / "seq.prob", "spot_prob", expected_length=49)
    assert m.shape == (49, 49)
