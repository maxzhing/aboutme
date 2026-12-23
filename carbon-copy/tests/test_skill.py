"""The AI can't fool itself: planted skill in, the right results out."""
from engine import skilltest


def test_skill_test_passes(cfg):
    out = skilltest.run(cfg, runs=200, levels=(0.0, .04))
    assert skilltest.verdict(out) == []
