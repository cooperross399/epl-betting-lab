"""A price-feed token the private repository refuses makes the run degraded.

From 2026-12-01 every Matchday Refresh answered `Authentication failed` from
cooperross399/epl-price-feed: the fine-grained `EPL_PRICE_FEED_TOKEN` had
stopped working. The restore step said "No price feed yet; live CLV will
report zero coverage, which is true", which it was not; the publish step
failed under `continue-on-error`; every run stayed green; and the card's
closing-line check fell from 26 of 50 captured picks to 0 of 50. Three days
of closing prices were never saved, and nothing said so.

The health step now asks the private repository whether it answers, and a
refusal (or no token at all) is a line in `run_degraded.txt`, so the run goes
red and the card says why.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
REMOTE_SH = ROOT / "scripts" / "price_feed_remote.sh"


def _health_step() -> dict:
    spec = yaml.safe_load((ROOT / ".github/workflows/matchday-refresh.yml").read_text())
    for step in list(spec["jobs"].values())[0]["steps"]:
        if step.get("id") == "health":
            return step
    raise AssertionError("no health step")


TOKEN_NAME = "EPL_PRICE_FEED_TOKEN"


def _feed_health(tmp_path: Path, token: str | None, git_exit: int) -> str:
    stub = tmp_path / "bin"
    stub.mkdir()
    git = stub / "git"
    git.write_text(f"#!/usr/bin/env bash\nexit {git_exit}\n")
    git.chmod(0o755)
    env = {"PATH": f"{stub}:{os.environ['PATH']}", "HOME": str(tmp_path)}
    if token is not None:
        env.update({TOKEN_NAME: token})
    result = subprocess.run(
        ["bash", "-c", f". '{REMOTE_SH}' && feed_health"],
        env=env, capture_output=True, text=True, check=True,
    )
    return result.stdout.strip()


def test_a_refused_token_is_named(tmp_path):
    line = _feed_health(tmp_path, "not-a-real-token", 128)
    assert "refused" in line
    assert "EPL_PRICE_FEED_TOKEN" in line
    assert "not-a-real-token" not in line


def test_a_missing_token_is_named(tmp_path):
    line = _feed_health(tmp_path, None, 0)
    assert "not set" in line


def test_a_working_token_says_nothing(tmp_path):
    assert _feed_health(tmp_path, "not-a-real-token", 0) == ""


def test_the_health_step_records_it():
    step = _health_step()
    assert step["env"][TOKEN_NAME].replace(" ", "") == "${{secrets." + TOKEN_NAME + "}}"
    script = step["run"]
    assert ". scripts/price_feed_remote.sh" in script
    assert "feed_health >> run_degraded.txt" in script
    # Before the line that decides degraded=true from the file.
    assert script.index("feed_health") < script.index('if [ -s run_degraded.txt ]')


def test_the_restore_step_no_longer_calls_an_unread_feed_true():
    spec = yaml.safe_load((ROOT / ".github/workflows/matchday-refresh.yml").read_text())
    restore = next(s for s in list(spec["jobs"].values())[0]["steps"]
                   if s.get("name") == "Restore the price feed before anything reads it")
    assert "which is true" not in restore["run"]
