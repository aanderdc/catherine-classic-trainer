# Catherine Classic - Teleport, Gold & Karma Trainer

A lightweight, standalone Python trainer/mod for **Catherine Classic (Steam / PC)** — **no Cheat Engine required**.

## Features

- **Teleport to Goal (`F5`)**: Climbs loaded tower chunks and teleports Vincent straight onto the stage's Goal tile (and activates Gold score automatically when reaching the goal).
- **Instant Gold Score (`F6`)**: Sets the current stage score to `500000` to guarantee a Gold Prize.
- **Live Karma Meter (`F7` / `F8`)**: Displays your exact Karma value (`0–255`, Chaos / Neutral / Order) in real time and lets you shift it anytime:
  - `F7` → `+15` toward **Order (Blue)**
  - `F8` → `-15` toward **Chaos (Red)**
- **No Alt+Tab / Pause needed**: Uses Windows' official `RegisterHotKey` API with a subtle audio beep confirming each action.
- **Zero external dependencies**: 100% open-source Python standard library (`ctypes` + Win32 API).

## Requirements

- **Catherine Classic** (Steam PC version, `Catherine.exe`)
- **Python 3.x** on Windows

## Usage

1. Download and extract the files (or clone this repo).
2. Double-click **`catherine_trainer.py`** (or run `python catherine_trainer.py` in PowerShell/CMD).
3. Launch **Catherine Classic** from Steam — the trainer attaches automatically.
4. Use the hotkeys in-game:

| Hotkey | Action |
| :--- | :--- |
| `F5` | Teleport up to the highest loaded block / straight onto the Goal tile (+ Gold) |
| `F6` | Set score to `500000` (Gold Prize) |
| `F7` | Karma `+15` (Order / Blue) |
| `F8` | Karma `-15` (Chaos / Red) |
| `Ctrl+C` | Exit trainer |

> **Tip:** Because *Catherine Classic* streams tower chunks as you climb, press `F5` 2–3 times on tall stages until the Goal area loads and Vincent lands on the Goal tile.

## Changelog

- **v1.0.2**: Added a 1.2s anti-crash cooldown on `F5` (prevents crashing if `F5` is pressed rapidly while a tower chunk is still loading) and prevented re-teleporting once Vincent is already on the Goal tile.
- **v1.0.1**: Switched global hotkeys from `GetAsyncKeyState` to Windows' official `RegisterHotKey` API and removed the `.bat` wrapper from the release zip to avoid antivirus / VirusTotal false positives.
- **v1.0.0**: Initial release.

## Antivirus / VirusTotal Note

Game trainers use standard Windows memory APIs (`ReadProcessMemory` / `WriteProcessMemory`) to read and modify game values in RAM. Some heuristic scanners may occasionally flag trainers as false positives — the entire script is plain-text open-source Python in this repository so you can inspect every single line yourself.

## Disclaimer

For **single-player / offline use only**. Use at your own risk and back up your save files if desired.

## License

MIT License — see [LICENSE](LICENSE).
