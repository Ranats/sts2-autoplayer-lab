# STS AutoPlayer Lab

WIP research repository for local Slay the Spire 2 autoplay, live-state observation, and decision-loop experiments.

This repository is intended to stand on its own for autoplay research. It keeps the read-only memory and managed-state probing needed to stabilize automation, but drops the managed-controls product surface and write-oriented tooling.

## Current Focus

- live observe-decide-act loops
- Windows input and capture backend experiments
- heuristic and model-assisted action selection
- run logging, trace analysis, and KB overlay learning
- OCR plus read-only managed/memory probing as supporting instrumentation for more stable state detection

## Status

This is not a polished public release.

- APIs and CLI commands may change without notice
- this repo intentionally excludes managed-controls GUI, license gating, memory writes, and bridge/mod write paths
- expect rough edges around local environment setup and live game compatibility

## Quick Start

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e .
pip install pytesseract
```

Create or refresh the example profile:

```powershell
python -m sts_bot.cli write-example-profile
```

Useful lab entrypoints:

```powershell
python -m sts_bot.cli probe-live --profile profiles\windows.example.json
python -m sts_bot.cli probe-memory --profile profiles\windows.example.json
python -m sts_bot.cli probe-managed --profile profiles\windows.example.json
python -m sts_bot.cli run-live --profile profiles\windows.example.json
python -m sts_bot.cli run-live-loop --profile profiles\windows.example.json
python -m sts_bot.cli watch-live --profile profiles\windows.example.json --output observations\live.jsonl
python -m sts_bot.cli analyze --db data\runs.sqlite3
```

## Scope

This repository is meant to stand on its own for autoplay and autoclear research. Read-only managed and memory probes stay here because they support state acquisition for automation; managed-controls-specific product surfaces do not.
