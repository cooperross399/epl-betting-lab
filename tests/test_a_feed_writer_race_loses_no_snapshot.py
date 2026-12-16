"""A Closing Snapshot that loses the race to another feed writer still publishes (2026-12-13).

Matchday Refresh pushed to the private price feed between the 19:30 Closing
Snapshot's restore and its publish. The snapshot's copy was then two lines
short of the tip, the shrink guard refused, and that slot's 3,290 near-kickoff
prices never reached the feed. The publish step now merges its copy onto the
tip it parents on: every branch row kept, this run's rows added. The guard
still runs after the merge.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github" / "workflows" / "closing-snapshot.yml"


def _branch_module():
    spec = importlib.util.spec_from_file_location("price_feed_branch", ROOT / "scripts" / "price_feed_branch.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


HEADER = "observed_at,provider_event_id,market,selection,book,american_odds\n"


def test_a_snapshot_merged_onto_a_newer_tip_keeps_both_writers_rows(tmp_path):
    branch_mod = _branch_module()
    restored = HEADER + "2026-12-13T09:00:00+00:00,e1,1x2,home,FanDuel,120\n"
    # Another writer pushed its observation after this run restored.
    tip = tmp_path / "tip.csv"
    tip.write_text(restored + "2026-12-13T19:30:01+00:00,e1,1x2,home,FanDuel,115\n")
    # This run: the restored copy plus its own observation.
    local = tmp_path / "price_feed.csv"
    local.write_text(restored + "2026-12-13T19:30:20+00:00,e1,1x2,home,FanDuel,110\n")
    before, after = branch_mod.merge(tip, local)
    lines = local.read_text().splitlines()
    assert lines[0] + "\n" == HEADER
    assert len(lines) - 1 == after == 3
    assert any(",115" in line for line in lines) and any(",110" in line for line in lines)
    # Never fewer rows than the tip: the shrink guard cannot be tripped by the race.
    assert after >= len(tip.read_text().splitlines()) - 1


def test_a_tip_row_is_never_dropped_even_when_duplicated(tmp_path):
    branch_mod = _branch_module()
    row = "2026-12-13T09:00:00+00:00,e1,1x2,home,FanDuel,120\n"
    tip = tmp_path / "tip.csv"
    tip.write_text(HEADER + row + row)
    local = tmp_path / "price_feed.csv"
    local.write_text(HEADER + row)
    branch_mod.merge(tip, local)
    assert local.read_text() == HEADER + row + row


def test_different_headers_are_refused_and_the_local_file_left_alone(tmp_path):
    branch_mod = _branch_module()
    tip = tmp_path / "tip.csv"
    tip.write_text("a,b\n1,2\n")
    local = tmp_path / "price_feed.csv"
    local.write_text(HEADER + "x\n")
    with pytest.raises(LookupError):
        branch_mod.merge(tip, local)
    assert local.read_text() == HEADER + "x\n"


def test_the_closing_snapshot_merges_before_the_shrink_guard():
    text = WORKFLOW.read_text()
    merge_at = text.index('python scripts/price_feed_branch.py merge "$TIP" "data/processed/$FEED"')
    guard_at = text.index("A feed would lose rows")
    assert merge_at < guard_at
    # The guard itself is still there and still refuses.
    assert 'if [ "$NOW_ROWS" -lt "$WAS_ROWS" ]; then' in text
