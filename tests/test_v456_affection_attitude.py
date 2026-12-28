"""v4.5.6：低好感态度与心情标签回归。"""

from __future__ import annotations

import unittest
from types import SimpleNamespace

from humanoid.data.mood_map import generate_mood_tag
from humanoid.emotion import EmotionLayer


class _Mood:
    def __init__(self, record):
        self._record = record

    def profile(self, user_id):
        return self._record

    def logs(self, user_id, limit=0):
        return []


class _Core:
    def __init__(self, record):
        self.mood = _Mood(record)
        self.energy = SimpleNamespace(energy=60.0)
        self.config = SimpleNamespace(cycle_phase_index=lambda day: 4)
        self.clock = SimpleNamespace(today_str=lambda: "2026-12-28")
        self.role_id = "bot1"
        self._scope = SimpleNamespace(get_self=lambda key, default=None: default)

    def now_epoch(self):
        return 1_000_000.0


class LowAffectionAttitudeTest(unittest.TestCase):
    def test_affection_five_is_disgust(self):
        record = {
            "affection": 5.0, "base_affection": 5.0,
            "libido": 34.0, "base_libido": 34.0,
            "aggression": 28.0, "base_aggression": 28.0,
            "last_interaction": 1_000_000.0,
        }
        layer = EmotionLayer(_Core(record))
        text = layer.absolute_attitude(record)
        self.assertIn("厌恶", text)
        score, attitude = layer._attitude(record, "u", 0)
        self.assertGreaterEqual(score, 0.7)
        self.assertIn("厌恶", attitude)

    def test_low_affection_mood_tag_is_not_plain(self):
        tag = generate_mood_tag(5.0, 0.0, 0.0, 60.0, seed=("b", "2026-12-28"))
        self.assertTrue(any(w in tag for w in ("厌恶", "反感", "不想理人")), tag)
        self.assertNotIn("自然", tag)


if __name__ == "__main__":
    unittest.main()
