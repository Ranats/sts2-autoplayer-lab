from __future__ import annotations

import io
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from sts_bot.cli import build_parser, main
from sts_bot.managed_probe import ManagedEnemySnapshot, ManagedPowerSnapshot
from sts_bot.models import GameState, ScreenKind


class CliSurfaceTest(unittest.TestCase):
    def test_parser_excludes_managed_controls_commands(self) -> None:
        parser = build_parser()
        subparsers = next(action for action in parser._actions if getattr(action, "choices", None))

        self.assertNotIn("managed-control-ui", subparsers.choices)
        self.assertNotIn("set-managed-block", subparsers.choices)
        self.assertNotIn("bridge-apply-power", subparsers.choices)
        self.assertIn("probe-managed", subparsers.choices)
        self.assertIn("run-live-loop", subparsers.choices)

    @patch("sts_bot.cli._load_profile_for_live", return_value=SimpleNamespace())
    @patch("sts_bot.cli.WindowsStsAdapter")
    def test_main_probe_memory_renders_memory_payload(self, mock_adapter_cls, _mock_load_profile) -> None:
        adapter = mock_adapter_cls.return_value
        adapter.probe_fast.return_value = GameState(
            screen=ScreenKind.BATTLE,
            act=1,
            floor=6,
            hp=55,
            max_hp=80,
            energy=1,
            gold=99,
            character="Ironclad",
        )
        adapter.probe_memory.return_value = {
            "module": "sts2.dll",
            "cached": False,
            "values": {"gold": 111, "hp": 61, "max_hp": 80},
            "fields": {
                "gold": {"source": "memory", "value": 111, "error": None},
                "hp": {"source": "memory", "value": 61, "error": None},
            },
            "player_powers": [{"type": "MegaCrit.Sts2.Core.Models.Powers.StrengthPower", "amount": 2, "address": "0x1"}],
            "enemies": [
                {
                    "address": "0xenemy",
                    "current_hp": 33,
                    "max_hp": 40,
                    "block": 12,
                    "powers": [{"type": "MegaCrit.Sts2.Core.Models.Powers.WeakPower", "amount": 1, "address": "0x2"}],
                }
            ],
            "errors": [],
        }

        with patch("sys.argv", ["sts-lab", "probe-memory", "--profile", "profiles\\windows.example.json"]):
            with patch("sys.stdout", new_callable=io.StringIO) as stdout:
                main()

        rendered = stdout.getvalue()
        self.assertIn("screen=battle", rendered)
        self.assertIn("memory_module=sts2.dll", rendered)
        self.assertIn("memory_value=gold:111", rendered)
        self.assertIn("memory_field=hp source=memory value=61 error=None", rendered)
        self.assertIn("player_power=MegaCrit.Sts2.Core.Models.Powers.StrengthPower amount=2 address=0x1", rendered)
        self.assertIn("enemy=0xenemy hp=33/40 block=12", rendered)
        adapter.probe_memory.assert_called_once_with(screen=ScreenKind.BATTLE)

    @patch("sts_bot.cli._load_profile_for_live", return_value=SimpleNamespace())
    @patch("sts_bot.cli.create_runtime")
    @patch("sts_bot.cli.probe_managed_numeric")
    def test_main_probe_managed_renders_snapshot(self, mock_probe_managed, mock_create_runtime, _mock_load_profile) -> None:
        mock_create_runtime.return_value = SimpleNamespace(target=SimpleNamespace(pid=2348), close=lambda: None)
        mock_probe_managed.return_value = SimpleNamespace(
            floor=7,
            ascension=4,
            hp=28,
            max_hp=80,
            block=0,
            gold=460,
            energy=3,
            max_energy=3,
            player_powers=[ManagedPowerSnapshot("0x8583cde0", "MegaCrit.Sts2.Core.Models.Powers.StrengthPower", 10)],
            enemies=[
                ManagedEnemySnapshot(
                    "0x82be34a0",
                    30,
                    61,
                    0,
                    [ManagedPowerSnapshot("0x8582b720", "MegaCrit.Sts2.Core.Models.Powers.VulnerablePower", 4)],
                )
            ],
            to_dict=lambda: {"floor": 7},
        )

        with patch("sys.argv", ["sts-lab", "probe-managed", "--profile", "profiles\\windows.example.json"]):
            with patch("sys.stdout", new_callable=io.StringIO) as stdout:
                main()

        rendered = stdout.getvalue()
        self.assertIn("floor=7 ascension=4 hp=28/80 gold=460 energy=3/3", rendered)
        self.assertIn("player_power=MegaCrit.Sts2.Core.Models.Powers.StrengthPower amount=10 address=0x8583cde0", rendered)
        self.assertIn("enemy=0x82be34a0 hp=30/61 block=0", rendered)
        mock_probe_managed.assert_called_once_with(2348, workspace_dir=Path.cwd())
