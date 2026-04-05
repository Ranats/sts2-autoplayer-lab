from __future__ import annotations

import unittest

from sts_bot.managed_probe import (
    ManagedEnemySnapshot,
    ManagedPowerSnapshot,
    ManagedProbeSnapshot,
)


class ManagedProbeSnapshotTest(unittest.TestCase):
    def test_from_payload_parses_numeric_summary_and_extras(self) -> None:
        snapshot = ManagedProbeSnapshot.from_payload(
            {
                "pid": 2348,
                "runtime_version": "9.0.4",
                "floor": 6,
                "ascension": 4,
                "gold": 453,
                "hp": 29,
                "max_hp": 80,
                "block": 5,
                "energy": 2,
                "max_energy": 3,
                "objects": {"player": "0x857de060"},
                "sources": {"gold": "NTopBarGold._currentGold"},
                "player_powers": [
                    {
                        "address": "0x82bf0000",
                        "type": "MegaCrit.Sts2.Core.Models.Powers.StrengthPower",
                        "amount": 2,
                    }
                ],
                "enemies": [
                    {
                        "address": "0x82be34a0",
                        "current_hp": 53,
                        "max_hp": 61,
                        "block": 0,
                        "powers": [
                            {
                                "address": "0x82bf0100",
                                "type": "MegaCrit.Sts2.Core.Models.Powers.VulnerablePower",
                                "amount": 1,
                            }
                        ],
                    }
                ],
            }
        )

        self.assertEqual(snapshot.pid, 2348)
        self.assertEqual(snapshot.floor, 6)
        self.assertEqual(snapshot.block, 5)
        self.assertEqual(snapshot.player_powers, [ManagedPowerSnapshot("0x82bf0000", "MegaCrit.Sts2.Core.Models.Powers.StrengthPower", 2)])
        self.assertEqual(
            snapshot.enemies,
            [
                ManagedEnemySnapshot(
                    "0x82be34a0",
                    53,
                    61,
                    0,
                    [ManagedPowerSnapshot("0x82bf0100", "MegaCrit.Sts2.Core.Models.Powers.VulnerablePower", 1)],
                )
            ],
        )
        self.assertEqual(snapshot.to_dict()["gold"], 453)

    def test_from_payload_defaults_missing_arrays_and_maps(self) -> None:
        snapshot = ManagedProbeSnapshot.from_payload(
            {
                "pid": 1,
                "runtime_version": "9.0.0",
                "floor": 1,
                "ascension": 0,
                "gold": 99,
                "hp": 80,
                "max_hp": 80,
                "block": 0,
                "energy": 3,
                "max_energy": 3,
            }
        )

        self.assertEqual(snapshot.objects, {})
        self.assertEqual(snapshot.sources, {})
        self.assertEqual(snapshot.player_powers, [])
        self.assertEqual(snapshot.enemies, [])
