"""Portable tests. No local match history or live game window required."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

import recorder
import version_gate as gate
from world_stats16 import LIVE, REPORT_NAME, SIGNAL, assets, publish


class ArchiveTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.game = recorder.Recorder(self.root)
        self.frame = np.zeros((360, 640, 3), np.uint8)

    def snapshot(self):
        publish(self.root)
        js = (self.root / LIVE).read_text(encoding="utf8")
        return json.loads(js.removeprefix("window.arenaLoad(").removesuffix(");"))

    def stage(self, name, **values):
        return self.game.observe(self.frame, dict(stage=name, **values))

    def test_empty_profile(self):
        self.assertEqual(self.snapshot()["matches"], [])
        self.assertTrue((self.root / REPORT_NAME).is_file())
        self.assertTrue((self.root / SIGNAL).is_file())
        self.assertFalse(publish(self.root))

    def test_once_after_result_and_restart(self):
        self.stage("final")
        self.stage("lineup", bannedLeft=1, bannedRight=3)
        initial = self.snapshot()
        self.assertEqual(initial["pending"], 1)
        self.assertFalse(initial["matches"])
        self.stage("result", outcome="win")
        self.stage("result", outcome="win")
        self.game = recorder.Recorder(self.root)
        self.stage("result", outcome="win")
        finished = self.snapshot()
        self.assertEqual(len(finished["matches"]), 1)
        match, = finished["matches"]
        self.assertTrue(match["win"])
        self.assertEqual((match["i"], match["j"]), (1, 3))
        self.assertEqual(finished["pending"], 0)
        self.assertGreater(finished["revision"], initial["revision"])

    def test_no_history_or_invented_loss(self):
        self.stage("result", outcome="loss", source="history")
        self.stage("result", outcome=None)
        self.assertFalse(self.snapshot()["matches"])
        self.stage("result", outcome="loss")
        self.assertFalse(self.snapshot()["matches"][0]["win"])

    def test_retry_after_lock(self):
        self.stage("lineup")
        with patch("recorder.atomic_write", side_effect=PermissionError("locked")):
            with self.assertRaises(PermissionError):
                self.stage("result", outcome="win")
        self.stage("result", outcome="win")
        self.assertEqual(len(self.snapshot()["matches"]), 1)

    def test_two_games(self):
        self.stage("final")
        self.stage("result", outcome="win")
        self.stage("preban")
        self.stage("lineup")
        self.stage("result", outcome="loss")
        self.assertEqual([r["win"] for r in self.snapshot()["matches"]], [True, False])

    def test_catalog_and_templates(self):
        tpl, heroes = assets()
        self.assertIn("/*__DATA__*/", tpl)
        self.assertIn("c2066", heroes)
        self.assertTrue(all(h["src"].startswith("data:image/") for h in heroes.values()))
        self.assertEqual(recorder.classify(self.frame)["stage"], "unknown")


class PolicyTests(unittest.TestCase):
    def test_published_policy(self):
        data = (Path(__file__).parent / "update-policy.json").read_bytes()
        policy = gate._evaluate(data, gate.VERSION, "test")
        self.assertEqual(policy.state, "current")
        newer = json.loads(data)
        newer.update(minimum_version="99.0.0", latest_version="99.0.0")
        self.assertFalse(gate._evaluate(json.dumps(newer).encode(), gate.VERSION, "test").allowed)

    def test_offline(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertTrue(gate.check_policy(endpoint="", cache_path=Path(tmp)/"cache.json").allowed)


if __name__ == "__main__":
    unittest.main()
