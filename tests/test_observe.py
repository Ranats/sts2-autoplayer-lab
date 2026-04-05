from __future__ import annotations

import json
import shutil
import unittest
from pathlib import Path

from sts_bot.observe import ObservationRecord, append_jsonl


class ObserveTest(unittest.TestCase):
    def test_append_jsonl_writes_record(self) -> None:
        tmp_path = Path(__file__).resolve().parents[1] / "tmp" / "test_observe_outputs"
        if tmp_path.exists():
            shutil.rmtree(tmp_path)
        tmp_path.mkdir(parents=True, exist_ok=True)
        try:
            path = tmp_path / "obs.jsonl"
            record = ObservationRecord(
                timestamp=1.0,
                sample_index=1,
                screen="battle",
                act=1,
                floor=2,
                hp=10,
                max_hp=20,
                gold=99,
                energy=3,
                actions=[],
                anchor_scores={"battle_anchor": 0.98},
                metrics={"hp": [10, 20]},
                capture_path="frames/0001_battle.png",
            )
            append_jsonl(path, record)

            data = json.loads(path.read_text(encoding="utf-8").strip())
            self.assertEqual(data["screen"], "battle")
            self.assertEqual(data["anchor_scores"]["battle_anchor"], 0.98)
            self.assertEqual(data["sample_index"], 1)
        finally:
            if tmp_path.exists():
                shutil.rmtree(tmp_path)


if __name__ == "__main__":
    unittest.main()
