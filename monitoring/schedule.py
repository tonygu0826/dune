"""Determine whether a Toronto reporting date still needs an archive."""
from __future__ import annotations

import json
import os
import subprocess
from datetime import date, datetime
from zoneinfo import ZoneInfo

ZONE = ZoneInfo("America/Toronto")
REPORT_HOUR = 9


def target(local: datetime) -> datetime:
    return local.astimezone(ZONE).replace(hour=REPORT_HOUR, minute=0, second=0, microsecond=0)


def find_report(day: date, artifacts: list[dict]) -> int | None:
    """Only a published, nonempty main artifact for this local day counts."""
    for artifact in artifacts:
        run = artifact.get("workflow_run") or {}
        if (artifact.get("name") != f"dune-daily-report-{day}"
                or artifact.get("expired", True) or not artifact.get("size_in_bytes")
                or run.get("head_branch") != "main" or not run.get("id")):
            continue
        created = datetime.fromisoformat(artifact["created_at"]).astimezone(ZONE)
        if created.date() == day and created >= target(created):
            return run["id"]
    return None


def lookup(day: date) -> int | None:
    # gh is preinstalled on the hosted runner. The token is scoped to this step.
    path = f"repos/{os.environ['GITHUB_REPOSITORY']}/actions/artifacts"
    response = subprocess.check_output(
        ["gh", "api", f"{path}?name=dune-daily-report-{day}&per_page=100"],
        text=True, timeout=25,
    )
    return find_report(day, json.loads(response)["artifacts"])


def decide(mode: str, now: datetime, find=lookup) -> tuple[bool, str]:
    local = now.astimezone(ZONE)
    if mode == "test":
        return True, "isolated test, no daily archive or baseline update"
    if mode != "daily":
        raise ValueError("Unsupported report mode")
    if local < target(local):
        return False, "before 09:00 in Toronto"
    existing = find(local.date())
    if existing is not None:
        return False, f"already archived by run {existing}"
    return True, "no daily report yet"


def main():
    now = datetime.now(ZONE)
    mode = os.environ.get("REPORT_MODE") or "daily"
    due, reason = decide(mode, now)
    print(f"Toronto {now.isoformat()} | {mode} | {reason}")
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as stream:
        print(f"run={str(due).lower()}", file=stream)
        print(f"day={now.date()}", file=stream)
        print(f"mode={mode}", file=stream)
    if not due:
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as stream:
            print(f"Toronto {now.isoformat()} · skipped ({reason}).", file=stream)


if __name__ == "__main__":
    main()
