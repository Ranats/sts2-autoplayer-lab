# STS AutoPlayer Lab

WIP research repository for local Slay the Spire 2 autoplay, live-state observation, and decision-loop experiments.

This repository was cut out from the mixed `sts-managed-controls` working tree so autoplay work can continue independently from the public `STS Managed Controls` release track.

## Current Focus

- live observe-decide-act loops
- Windows input and capture backend experiments
- heuristic and model-assisted action selection
- run logging, trace analysis, and KB overlay learning
- managed/memory probing as supporting research instrumentation

## Status

This is not a polished public release.

- APIs and CLI commands may change without notice
- some managed-controls-era helper modules are still present while the split is being cleaned up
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
python -m sts_bot.cli run-live --profile profiles\windows.example.json
python -m sts_bot.cli run-live-loop --profile profiles\windows.example.json
python -m sts_bot.cli watch-live --profile profiles\windows.example.json --output observations\live.jsonl
python -m sts_bot.cli analyze --db data\runs.sqlite3
```

## Split Note

`STS Managed Controls` remains the public-facing release in its own repository. This repository is the working area for autoplay and automation research.
