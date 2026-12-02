# Catherine Classic - Teleport, Gold & Karma Trainer

A lightweight, standalone Python trainer/mod for **Catherine Classic (Steam / PC)** — **no Cheat Engine required**.

## Features

- **Teleport to Goal (`F5`)**: Climbs loaded tower chunks and teleports Vincent straight onto the stage's Goal tile (and activates Gold score automatically when reaching the goal).
- **Instant Gold Score (`F6`)**: Sets the current stage score to `500000` to guarantee a Gold Prize.
- **Live Karma Meter (`F7` / `F8`)**: Displays your exact Karma value (`0–255`, Chaos / Neutral / Order) in real time and lets you shift it anytime:
  - `F7` → `+15` toward **Order (Blue)**
  - `F8` → `-15` toward **Chaos (Red)**
- **No Alt+Tab / Pause needed**: Global hotkeys work while playing in fullscreen, with a subtle audio beep confirming each action.
- **Zero external dependencies**: Uses only Python's standard library (`ctypes` + Win32 API).

## Requirements

- **Catherine Classic** (Steam PC version, `Catherine.exe`)
- **Python 3.x** on Windows

## Usage

1. Download and extract the files (or clone this repo).
2. Double-click **`Iniciar_Mod_Catherine.bat`** (or run `python catherine_trainer.py`).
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

## Disclaimer

For **single-player / offline use only**. Use at your own risk and back up your save files if desired.

## License

MIT License — see [LICENSE](LICENSE).
