from __future__ import annotations

import json
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

from sts_bot.config import CalibrationProfile
from sts_bot.windowing import WindowLocator, WindowSelector


class ManagedProbeError(RuntimeError):
    pass


@dataclass(frozen=True)
class ManagedPowerSnapshot:
    address: str
    type_name: str
    amount: int

    @classmethod
    def from_payload(cls, payload: object) -> "ManagedPowerSnapshot":
        data = _require_dict(payload, "player power")
        return cls(
            address=str(data.get("address", "")),
            type_name=str(data.get("type", "")),
            amount=_parse_int(data.get("amount"), "player power amount"),
        )

    def to_dict(self) -> dict[str, object]:
        return {
            "address": self.address,
            "type": self.type_name,
            "amount": self.amount,
        }


@dataclass(frozen=True)
class ManagedEnemySnapshot:
    address: str
    current_hp: int
    max_hp: int
    block: int
    powers: list[ManagedPowerSnapshot] = field(default_factory=list)

    @classmethod
    def from_payload(cls, payload: object) -> "ManagedEnemySnapshot":
        data = _require_dict(payload, "enemy")
        return cls(
            address=str(data.get("address", "")),
            current_hp=_parse_int(data.get("current_hp"), "enemy current_hp"),
            max_hp=_parse_int(data.get("max_hp"), "enemy max_hp"),
            block=_parse_int(data.get("block"), "enemy block"),
            powers=[
                ManagedPowerSnapshot.from_payload(item)
                for item in _parse_list(data.get("powers"), "enemy powers")
            ],
        )

    def to_dict(self) -> dict[str, object]:
        return {
            "address": self.address,
            "current_hp": self.current_hp,
            "max_hp": self.max_hp,
            "block": self.block,
            "powers": [power.to_dict() for power in self.powers],
        }


@dataclass(frozen=True)
class ManagedProbeSnapshot:
    pid: int
    runtime_version: str
    floor: int
    ascension: int
    gold: int
    hp: int
    max_hp: int
    block: int
    energy: int
    max_energy: int
    objects: dict[str, str] = field(default_factory=dict)
    sources: dict[str, str] = field(default_factory=dict)
    player_powers: list[ManagedPowerSnapshot] = field(default_factory=list)
    enemies: list[ManagedEnemySnapshot] = field(default_factory=list)

    @classmethod
    def from_payload(cls, payload: object) -> "ManagedProbeSnapshot":
        data = _require_dict(payload, "managed probe payload")
        return cls(
            pid=_parse_int(data.get("pid"), "pid"),
            runtime_version=str(data.get("runtime_version", "")),
            floor=_parse_int(data.get("floor"), "floor"),
            ascension=_parse_int(data.get("ascension"), "ascension"),
            gold=_parse_int(data.get("gold"), "gold"),
            hp=_parse_int(data.get("hp"), "hp"),
            max_hp=_parse_int(data.get("max_hp"), "max_hp"),
            block=_parse_int(data.get("block"), "block"),
            energy=_parse_int(data.get("energy"), "energy"),
            max_energy=_parse_int(data.get("max_energy"), "max_energy"),
            objects=_parse_str_dict(data.get("objects"), "objects"),
            sources=_parse_str_dict(data.get("sources"), "sources"),
            player_powers=[
                ManagedPowerSnapshot.from_payload(item)
                for item in _parse_list(data.get("player_powers"), "player_powers")
            ],
            enemies=[
                ManagedEnemySnapshot.from_payload(item)
                for item in _parse_list(data.get("enemies"), "enemies")
            ],
        )

    def to_dict(self) -> dict[str, object]:
        return {
            "pid": self.pid,
            "runtime_version": self.runtime_version,
            "floor": self.floor,
            "ascension": self.ascension,
            "gold": self.gold,
            "hp": self.hp,
            "max_hp": self.max_hp,
            "block": self.block,
            "energy": self.energy,
            "max_energy": self.max_energy,
            "objects": dict(self.objects),
            "sources": dict(self.sources),
            "player_powers": [power.to_dict() for power in self.player_powers],
            "enemies": [enemy.to_dict() for enemy in self.enemies],
        }


class ManagedSnapshotProbe:
    def __init__(self, *, workspace_dir: Path | None = None) -> None:
        self._workspace_dir = workspace_dir.resolve() if workspace_dir is not None else _repo_root()

    def probe_profile(self, profile: CalibrationProfile) -> ManagedProbeSnapshot:
        target = WindowLocator(_selector_for_profile(profile)).locate()
        return self.probe_pid(target.pid)

    def probe_pid(self, pid: int) -> ManagedProbeSnapshot:
        payload = self._run_helper(pid)
        return ManagedProbeSnapshot.from_payload(payload)

    def _run_helper(self, pid: int) -> dict[str, object]:
        helper_dll, runtimeconfig = self._ensure_probe_helper()
        dotnet = shutil.which("dotnet")
        if dotnet is None:
            raise ManagedProbeError("dotnet runtime not found")

        command = [
            dotnet,
            "exec",
            "--runtimeconfig",
            str(runtimeconfig),
            str(helper_dll),
            "--summary-json",
            str(pid),
        ]
        completed = subprocess.run(
            command,
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        if completed.returncode != 0:
            stderr = completed.stderr.strip() or completed.stdout.strip() or f"exit={completed.returncode}"
            raise ManagedProbeError(f"managed probe failed: {stderr}")

        stdout = completed.stdout.strip()
        if not stdout:
            raise ManagedProbeError("managed probe returned empty output")
        try:
            return _require_dict(json.loads(stdout), "managed probe payload")
        except json.JSONDecodeError:
            candidate = _extract_json_object(stdout)
            if candidate is None:
                raise ManagedProbeError("managed probe returned invalid json")
            try:
                return _require_dict(json.loads(candidate), "managed probe payload")
            except json.JSONDecodeError as exc:
                raise ManagedProbeError(f"managed probe returned invalid json: {exc}") from exc

    def _ensure_probe_helper(self) -> tuple[Path, Path]:
        helper_dir = self._helper_dir()
        source_path = helper_dir / "Program.cs"
        output_dll = helper_dir / "clrmd_probe.dll"
        runtimeconfig = helper_dir / "clrmd_probe.runtimeconfig.json"
        if not source_path.exists():
            raise ManagedProbeError(f"probe source not found: {source_path}")
        if not runtimeconfig.exists():
            raise ManagedProbeError(f"probe runtimeconfig not found: {runtimeconfig}")

        if not output_dll.exists() or output_dll.stat().st_mtime < source_path.stat().st_mtime:
            self._build_probe_helper(source_path=source_path, output_dll=output_dll)

        if not output_dll.exists():
            raise ManagedProbeError(f"probe binary not found: {output_dll}")
        return output_dll, runtimeconfig

    def _helper_dir(self) -> Path:
        return self._workspace_dir / "tmp" / "clrmd_probe"

    def _nuget_root(self) -> Path:
        return self._workspace_dir / "tmp" / "nuget"

    def _build_probe_helper(self, *, source_path: Path, output_dll: Path) -> None:
        csc_path = Path(r"C:\Program Files\Microsoft Visual Studio\18\Insiders\MSBuild\Current\Bin\Roslyn\csc.exe")
        if not csc_path.exists():
            raise ManagedProbeError(f"Roslyn csc.exe not found: {csc_path}")

        runtime_dir = _latest_dotnet_runtime_dir()
        runtime_refs: list[str] = []
        for path in runtime_dir.glob("*.dll"):
            name = path.name
            if name != "netstandard.dll" and not name.startswith("System") and not name.startswith("Microsoft"):
                continue
            if any(
                token in name
                for token in (
                    "Native",
                    "mscordaccore",
                    "mscordbi",
                    "mscorrc",
                    "coreclr",
                    "clrjit",
                    "clrgc",
                    "clretwrc",
                    "hostpolicy",
                )
            ):
                continue
            runtime_refs.append(f"/r:{path}")

        extra_refs = [
            _require_dependency(self._nuget_root() / "clrmd" / "pkg" / "lib" / "netstandard2.0" / "Microsoft.Diagnostics.Runtime.dll"),
            _require_dependency(self._nuget_root() / "netcoreclient0410" / "pkg" / "lib" / "netstandard2.0" / "Microsoft.Diagnostics.NETCore.Client.dll"),
            _require_dependency(self._nuget_root() / "system.collections.immutable" / "pkg" / "lib" / "netstandard2.0" / "System.Collections.Immutable.dll"),
            _require_dependency(self._nuget_root() / "system.runtime.compilerservices.unsafe" / "pkg" / "lib" / "netstandard2.0" / "System.Runtime.CompilerServices.Unsafe.dll"),
        ]
        copy_candidates = [
            self._nuget_root() / "clrmd" / "pkg" / "lib" / "netstandard2.0" / "Microsoft.Diagnostics.Runtime.dll",
            self._nuget_root() / "netcoreclient0410" / "pkg" / "lib" / "netstandard2.0" / "Microsoft.Diagnostics.NETCore.Client.dll",
            self._nuget_root() / "system.collections.immutable" / "pkg" / "lib" / "netstandard2.0" / "System.Collections.Immutable.dll",
            self._nuget_root() / "system.runtime.compilerservices.unsafe" / "pkg" / "lib" / "netstandard2.0" / "System.Runtime.CompilerServices.Unsafe.dll",
            self._nuget_root() / "microsoft.bcl.asyncinterfaces" / "pkg" / "lib" / "netstandard2.0" / "Microsoft.Bcl.AsyncInterfaces.dll",
            self._nuget_root() / "microsoft.extensions.logging" / "pkg" / "lib" / "netstandard2.0" / "Microsoft.Extensions.Logging.dll",
            self._nuget_root() / "microsoft.extensions.logging.abstractions" / "pkg" / "lib" / "netstandard2.0" / "Microsoft.Extensions.Logging.Abstractions.dll",
            self._nuget_root() / "microsoft.extensions.dependencyinjection.abstractions" / "pkg" / "lib" / "netstandard2.0" / "Microsoft.Extensions.DependencyInjection.Abstractions.dll",
            self._nuget_root() / "microsoft.extensions.options" / "pkg" / "lib" / "netstandard2.0" / "Microsoft.Extensions.Options.dll",
            self._nuget_root() / "microsoft.extensions.primitives" / "pkg" / "lib" / "netstandard2.0" / "Microsoft.Extensions.Primitives.dll",
        ]

        command = [
            str(csc_path),
            "/nologo",
            "/noconfig",
            "/nostdlib+",
            "/langversion:latest",
            "/t:exe",
            f"/out:{output_dll}",
            *runtime_refs,
            *[f"/r:{path}" for path in extra_refs],
            str(source_path),
        ]
        completed = subprocess.run(
            command,
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        if completed.returncode != 0:
            message = completed.stderr.strip() or completed.stdout.strip() or f"exit={completed.returncode}"
            raise ManagedProbeError(f"failed to compile managed probe helper: {message}")

        for source in copy_candidates:
            if source.exists():
                shutil.copy2(source, output_dll.parent / source.name)


def probe_managed_numeric(pid: int, *, workspace_dir: Path | None = None) -> ManagedProbeSnapshot:
    return ManagedSnapshotProbe(workspace_dir=workspace_dir).probe_pid(pid)


def probe_managed_pid(pid: int, *, workspace_dir: Path | None = None) -> dict[str, object]:
    return probe_managed_numeric(pid, workspace_dir=workspace_dir).to_dict()


def probe_managed_profile(profile: CalibrationProfile, *, workspace_dir: Path | None = None) -> dict[str, object]:
    return ManagedSnapshotProbe(workspace_dir=workspace_dir).probe_profile(profile).to_dict()


def _selector_for_profile(profile: CalibrationProfile) -> WindowSelector:
    return WindowSelector(
        process_name=profile.target_process_name,
        title_regex=profile.target_title_regex or profile.window_title,
        class_name=profile.target_class_name,
    )


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _latest_dotnet_runtime_dir() -> Path:
    root = Path(r"C:\Program Files\dotnet\shared\Microsoft.NETCore.App")
    versions = sorted((path for path in root.iterdir() if path.is_dir()), key=lambda item: item.name)
    if not versions:
        raise ManagedProbeError(f".NET runtime directory not found: {root}")
    return versions[-1]


def _require_dependency(path: Path) -> Path:
    if not path.exists():
        raise ManagedProbeError(f"managed probe dependency not found: {path}")
    return path


def _require_dict(payload: object, label: str) -> dict[str, object]:
    if not isinstance(payload, dict):
        raise ManagedProbeError(f"{label} must be a JSON object")
    return payload


def _parse_list(payload: object, label: str) -> list[object]:
    if payload is None:
        return []
    if not isinstance(payload, list):
        raise ManagedProbeError(f"{label} must be a JSON array")
    return payload


def _parse_str_dict(payload: object, label: str) -> dict[str, str]:
    if payload is None:
        return {}
    data = _require_dict(payload, label)
    return {str(key): str(value) for key, value in data.items()}


def _parse_int(value: object, label: str) -> int:
    if isinstance(value, bool) or value is None:
        raise ManagedProbeError(f"{label} must be an integer")
    try:
        return int(value)
    except (TypeError, ValueError) as exc:
        raise ManagedProbeError(f"{label} must be an integer") from exc


def _extract_json_object(stdout: str) -> str | None:
    lines = [line.strip() for line in stdout.splitlines() if line.strip()]
    for line in reversed(lines):
        if line.startswith("{") and line.endswith("}"):
            return line
    return None
