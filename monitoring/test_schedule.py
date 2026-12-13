import json
import os
import tempfile
import unittest
from datetime import date, datetime, timedelta
from pathlib import Path
from unittest.mock import Mock, patch

from run import archive_kind, main, timing
from schedule import ZONE, decide, find_report, lookup, target


class TorontoScheduleTests(unittest.TestCase):
    def test_first_eligible_second_in_winter_and_summer(self):
        for stamp in ("2026-01-15T14:00:00Z", "2026-07-01T13:00:00Z",
                      "2026-03-08T13:00:00Z", "2026-11-01T14:00:00Z"):
            now = datetime.fromisoformat(stamp)
            find = Mock(return_value=None)
            self.assertFalse(decide("daily", now - timedelta(seconds=1), find)[0])
            find.assert_not_called()
            self.assertTrue(decide("daily", now, find)[0])
            find.assert_called_once_with(now.date())
            self.assertEqual(target(now).hour, 9)

    def test_recovery_uses_actual_local_date_even_after_utc_midnight(self):
        now = datetime.fromisoformat("2026-12-13T04:59:59Z")
        find = Mock(return_value=None)
        self.assertTrue(decide("daily", now, find)[0])
        find.assert_called_once_with(date(2026, 12, 12))
        self.assertFalse(decide("daily", now + timedelta(seconds=1), find)[0])
        self.assertFalse(decide("daily", datetime.fromisoformat("2026-12-12T07:00:08Z"), find)[0])

    def test_retries_and_dispatches_skip_when_already_archived(self):
        for hour in (9, 12, 17, 21):
            now = datetime(2026, 12, 13, hour, 17, tzinfo=ZONE)
            due, message = decide("daily", now, lambda _: 987)
            self.assertFalse(due)
            self.assertIn("987", message)
            self.assertTrue(decide("daily", now, lambda _: None)[0])

    def test_test_mode_never_claims_the_daily_slot(self):
        now = datetime(2026, 12, 13, 2, tzinfo=ZONE)
        find = Mock()
        self.assertTrue(decide("test", now, find)[0])
        find.assert_not_called()
        self.assertEqual(archive_kind("test", {}), "test")
        with self.assertRaises(ValueError):
            decide("unsupported", now, find)

    def test_ignore_stale_wrong_branch_empty_expired_and_test_archives(self):
        day = date(2026, 12, 12)
        item = dict(name=f"dune-daily-report-{day}", size_in_bytes=100, expired=False,
                    workflow_run=dict(id=42, head_branch="main"), created_at="2026-12-13T00:20:00Z")
        for change in ({"name": f"dune-test-report-{day}"}, {"name": f"dune-incomplete-report-{day}"},
                       {"name": "dune-daily-report-2026-12-11"}, {"expired": True}, {"size_in_bytes": 0},
                       {"workflow_run": dict(id=99, head_branch="other")}, {"workflow_run": None},
                       {"created_at": "2026-12-12T13:59:59Z"}, {"created_at": "2026-12-13T05:00:00Z"}):
            self.assertIsNone(find_report(day, [item | change]))
        self.assertEqual(find_report(day, [item]), 42)
        with patch.dict(os.environ, {"GITHUB_REPOSITORY": "owner/repo"}), \
                patch("subprocess.check_output", return_value=json.dumps({"artifacts": [item]})) as api:
            self.assertEqual(lookup(day), 42)
            self.assertIn(f"name={item['name']}", api.call_args.args[0][-1])

    def test_only_complete_daily_observations_can_update_the_baseline(self):
        summary = {"http_ok": 28, "fallback_page_only": False, "critical": 1}
        self.assertEqual(archive_kind("daily", summary), "daily")
        self.assertEqual(archive_kind("daily", summary | {"http_ok": 0}), "incomplete")
        self.assertEqual(archive_kind("daily", summary | {"fallback_page_only": True}), "incomplete")

    def test_delay_and_calendar_gap_do_not_invent_past_observations(self):
        now = datetime(2026, 12, 11, 9, 17, 3, tzinfo=ZONE)
        info = timing("daily", now, {"checked_at": "2026-12-10T04:59:06Z"})
        self.assertEqual(info["intervening_dates"], 1)
        self.assertEqual(info["delay_seconds"], 1023)
        self.assertNotIn("intervening_dates", timing("daily", now, None))
        self.assertNotIn("delay_seconds", timing("test", now, None))

    def test_wrong_date_never_collects(self):
        with patch("sys.argv", ["run.py", "--kind", "daily", "--expected-date", "2000-01-01"]), \
                patch("sys.stderr"), patch("run.collect_site") as get:
            with self.assertRaises(SystemExit):
                main()
            get.assert_not_called()

    def test_failed_observation_leaves_diagnostics_and_is_retryable(self):
        local = datetime(2026, 12, 12, 9, 0, 7, tzinfo=ZONE)
        with tempfile.TemporaryDirectory() as tmp, patch("run.datetime") as clock, \
                patch("sys.argv", ["run.py", "--kind", "daily", "--output", tmp]), \
                patch("run.collect_site", side_effect=RuntimeError("failed")), \
                patch.dict(os.environ, {"GITHUB_OUTPUT": tmp + "/outputs"}, clear=True):
            clock.now.return_value = local
            self.assertEqual(main(), 1)
            output = (Path(tmp) / "outputs").read_text()
            self.assertIn("archive=dune-incomplete-report-2026-12-12", output)
            self.assertIn("save_baseline=false", output)
            report = (Path(tmp) / "daily-report.md").read_text()
            self.assertIn("09:00", report)
            self.assertIn("不能判定全站状态", report)
