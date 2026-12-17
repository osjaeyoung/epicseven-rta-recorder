"""Offline tests of the passive recorder's statistics worker and handover."""
from pathlib import Path
import tempfile
import json
import threading
import unittest
from unittest.mock import Mock, patch

import main
import world_stats16 as stats


class ReportIntegration(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "sample"
        self.policy = main.gate.PolicyDecision("current", "", "", "test")
        self.published = threading.Event()
        self.calls = []

    def publish(self, root):
        self.calls.append((root, threading.current_thread()))
        (root / main.REPORT_NAME).write_text("ok", encoding="utf-8")
        self.published.set()

    def test_only_auto_matches_in_dashboard_and_live_updates(self):
        self.root.mkdir()
        seed = self.root / stats.SOURCE
        seed.write_text(json.dumps({"older": [
            {"s": "cap", "id": "hidden-fixture"},
            {"s": "log", "id": "log-fixture", "t": "2026-01-01", "n": 9},
        ]}), encoding="utf8")
        record = self.root / "2026-01-02" / "match" / "기록.json"
        record.parent.mkdir(parents=True)
        for outcome, count in [("pending", 0), ("win", 1)]:
            record.write_text(json.dumps({"startedAt": "2026-01-02T14:00:00+09:00",
                                           "outcome": outcome}), encoding="utf8")
            self.assertTrue(stats.publish(self.root))
            feed = (self.root / stats.LIVE).read_text(encoding="utf8")
            rows = json.loads(feed.removeprefix("window.arenaLoad(").removesuffix(");"))["matches"]
            self.assertEqual([r["n"] for r in rows], list(range(1, count + 1)))
            self.assertEqual([r["s"] for r in rows], ["auto"] * count)
            html = (self.root / stats.REPORT_NAME).read_text(encoding="utf8")
            for payload in (html, feed):
                self.assertNotIn("hidden-fixture", payload)
                self.assertNotIn("log-fixture", payload)
            self.assertNotIn("밴픽 도우미", html)
            self.assertNotIn('id="sources"', html)
            self.assertNotIn("선별 캡처", html)
            self.assertIn("양 팀 비교", html)

    def test_start_periodic_retry_and_final_pass(self):
        watch = main.Monitor(self.root)
        watch.policy = self.policy

        def attempt(root):
            if publisher.call_count == 1:
                raise PermissionError("locked")
            self.publish(root)

        with patch("main.publish", side_effect=attempt) as publisher, patch("main.REPORT_INTERVAL", .03):
            watch.report_worker.start()
            try:
                self.assertTrue(self.published.wait(2))
            finally:
                watch.report_stop.set()
                watch.report_worker.join(2)
        self.assertFalse(watch.report_worker.is_alive())
        self.assertTrue(watch.report_status[1])
        self.assertGreaterEqual(len(self.calls), 2)
        self.assertEqual(set(self.calls), {(self.root, watch.report_worker)})

    def test_linked_reads_only_until_it_owns_capture_mutex(self):
        def sample():
            watch.done.set()
            raise RuntimeError("game offline")

        reader = Mock(side_effect=sample)
        watch = main.Monitor(self.root, reader, linked=True)
        with patch("main.gate.check_policy", return_value=self.policy), \
                patch("main.publish", side_effect=self.publish), \
                patch("main.claim_instance", side_effect=[False, True]) as acquire:
            watch.worker.start()
            try:
                self.assertTrue(self.published.wait(1.5))
                self.assertTrue(watch.linked)
                reader.assert_not_called()
                self.assertTrue(watch.done.wait(4))
            finally:
                watch.done.set()
                watch.worker.join(3)
        self.assertFalse(watch.linked)
        self.assertFalse(watch.worker.is_alive())
        self.assertFalse(watch.report_worker.is_alive())
        self.assertEqual(acquire.call_count, 2)
        reader.assert_called_once()
        self.assertGreaterEqual(len(self.calls), 2)

    def test_mandatory_update_blocks_reports_and_capture(self):
        watch = main.Monitor(self.root, Mock(), linked=True)
        blocked = main.gate.PolicyDecision("required", "필수 업데이트", "", "test")
        with patch("main.gate.check_policy", return_value=blocked), \
                patch("main.publish") as publish, patch("main.claim_instance") as acquire:
            watch.worker.start()
            watch.done.wait(.1)
            watch.done.set()
            watch.worker.join(2)
        acquire.assert_not_called()
        publish.assert_not_called()
        watch.reader.assert_not_called()
        self.assertFalse(self.root.exists())

    def test_open_local_report(self):
        watch = main.Monitor(self.root)
        watch.policy = self.policy
        with patch("main.os.startfile") as open_file:
            main.Window.open_report(Mock(watch=watch))
            open_file.assert_called_once_with(self.root / main.REPORT_NAME)


if __name__ == "__main__":
    unittest.main()
