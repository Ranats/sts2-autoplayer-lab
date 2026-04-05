from __future__ import annotations

import unittest
from pathlib import Path

from PIL import Image, ImageDraw

from sts_bot.adapters.windows_stub import WindowsStsAdapter
from sts_bot.managed_probe import ManagedEnemySnapshot, ManagedPowerSnapshot, ManagedProbeSnapshot
from sts_bot.models import ScreenKind


class WindowsStubSelfContainedTest(unittest.TestCase):
    def setUp(self) -> None:
        root = Path(__file__).resolve().parents[1]
        self.adapter = WindowsStsAdapter(root / "profiles" / "windows.example.json")

    def test_profile_prefers_gamepad_for_battle_scene(self) -> None:
        self.assertEqual(self.adapter.profile.scene_input_backends.get(ScreenKind.BATTLE.value), "gamepad")

    def test_target_detection_fallback_does_not_mark_blank_image(self) -> None:
        image = Image.new("RGB", (1086, 630), "black")

        self.assertFalse(self.adapter._selection_requires_target(image))

    def test_managed_probe_snapshot_converts_to_memory_snapshot(self) -> None:
        snapshot = ManagedProbeSnapshot(
            pid=2348,
            runtime_version="9.0.4",
            floor=6,
            ascension=4,
            gold=453,
            hp=29,
            max_hp=80,
            block=5,
            energy=2,
            max_energy=3,
            player_powers=[ManagedPowerSnapshot("0x82bf0000", "MegaCrit.Sts2.Core.Models.Powers.StrengthPower", 2)],
            enemies=[ManagedEnemySnapshot("0x82be34a0", 53, 61, 0, [])],
        )

        memory_snapshot = WindowsStsAdapter._managed_probe_snapshot_to_memory_snapshot(snapshot)

        self.assertEqual(memory_snapshot.module, "managed_probe")
        self.assertEqual(memory_snapshot.values["gold"], 453)
        self.assertEqual(memory_snapshot.values["energy"], 2)
        self.assertEqual(memory_snapshot.fields["hp"].value, 29)
