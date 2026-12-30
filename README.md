# Catherine Classic - In-Game Overlay Trainer (Teleport, Gold, Karma & Patrons)

> **⚠️ Beta / Testing Phase:** This trainer is still in active testing. Always keep a backup of your `SaveGame.bin` (`%APPDATA%\TheEccentricApe\Catherine\SaveGame.bin`) and use multiple save slots. Feedback and bug reports are very welcome!

A lightweight, standalone Python in-game overlay trainer/mod for **Catherine Classic (Steam / PC)** — **no Cheat Engine required**.

## Features

- **Collapsible Floating In-Game Overlay (`INSERT` / `F10` or click `▲ / ▼`)**: Stays on top of the game (use Borderless/Windowed mode), draggable, non-focus-stealing (`WS_EX_NOACTIVATE`), with clickable buttons AND global hotkeys.
- **Instant Language Toggle (`EN / ES`)**: Switch the entire trainer interface between English and Spanish with one click.
- **Teleport to Goal (`F5`)**: Safely climbs loaded tower chunks and teleports Vincent straight onto the stage's Goal tile (+ Gold score automatically). Includes anti-crash cooldown & safe hop ceiling.
- **Teleport Companion / Partner (`F11`) *(⚠️ Late-game story spoiler)*:** Teleports your climbing partner (Co-op 2P or NPC companion in late-game stages) onto an open safe block right next to Vincent, or straight onto the Goal tile once loaded — never touches bosses/enemies.
- **Confirmed Gold Prize (`F6`)**: Writes `500,000` directly into the live in-stage score (`[[[Puzzle + 0xC0] + 0x40] + 0x2EEC]`) read by `CalcStageScoreAndPrize` when clearing a stage — guaranteeing Gold Prize (`prize = 3`) on **every difficulty including Hard 9-5 & 9-6** and natively unlocking *The Golden Child* achievement (never touches Pillows `0x44D8`).
- **Live Karma Meter (`F7` / `F8`)**: Displays your exact Karma value (`0–255`, Chaos / Neutral / Order) with a live visual bar and lets you shift it anytime:
  - `F7` → `+15` toward **Order (Blue)**
  - `F8` → `-15` toward **Chaos (Red)**
- **Keep All Patrons Alive (`F9`) *(⚠️ Experimental / May occasionally fail)*:** Clears all 5 death flags and sets the 20 Stray Sheep bar/landing dialogue flags for Todd, Archie, Daniel, Justin, and Morgan. **Note:** NPC dialogue flags can sometimes fail or cause a bar seat to stay grayed out if you already entered the bar for that night or missed a time slot — always press `F9` **before** entering the Stray Sheep bar and keep backup saves.
- **Built-in Anti-Crash Toggle**: One-click toggle (enabled by default) that applies a `DrawSprite` invalid-pointer guard, limits `Catherine.exe` to 2 CPU cores (`CPU 0–1`), and sets `ABOVE_NORMAL` process priority.
- **Zero external dependencies**: 100% open-source Python standard library (`ctypes` + `tkinter`).

## Requirements

- **Catherine Classic** (Steam PC version, `Catherine.exe`)
- **Python 3.x** on Windows

## Usage

1. Download and extract the files (or clone this repo).
2. Double-click **`catherine_trainer.py`** (or run `pythonw catherine_trainer.py`).
3. Launch **Catherine Classic** from Steam (use **Borderless Windowed** in graphics settings so the overlay floats on top of the game).
4. Use the clickable buttons or global hotkeys:

| Hotkey | Action |
| :--- | :--- |
| `INSERT` / `F10` | Expand / collapse the floating overlay |
| `F5` | Teleport safely up to the highest loaded block / straight onto the Goal tile (+ Gold) |
| `F6` | Set live stage score to `500,000` (Confirmed Gold Prize on all stages including Hard 9-5 & 9-6) |
| `F7` | Karma `+15` (Order / Blue) |
| `F8` | Karma `-15` (Chaos / Red) |
| `F9` | Clear all 5 patron death flags (keep all secondary characters alive) |
| `F11` | *(Spoiler)* Teleport your climbing partner / companion next to Vincent or onto the Goal tile |

## Changelog

- **v1.6.1 (Hardened Confirmed Gold Prize + Safety Audit)**: Fixed `F5`/`F6` race condition (writes `500,000` to `PanelWork + 0x2EEC` **before** teleporting onto the Goal tile), strictly validates `PanelWork` mode and score range before writing, never overwrites sub-stage 1 records when in multi-stage nights (9-5 / 9-6), verifies `is_alive()` on every hotkey action, wraps hotkey dispatch in `try/except`, and added an explicit warning that `F9` NPC dialogue flags are experimental and may occasionally fail if used mid-bar.
- **v1.6.0 (Confirmed Gold Prize Fix for Hard 9-5 & 9-6)**: Fixed `F6` so it now writes `500,000` directly to the actual live in-stage score (`[[[Puzzle + 0xC0] + 0x40] + 0x2EEC]`, plus `SaveData + 0x7828` in mode 3) that `CalcStageScoreAndPrize` reads on stage clear. Previously `F6` only wrote `99,999` to the post-stage record, which got overwritten on stage clear and fell below the Hard 9-5/9-6 Gold thresholds. Now guarantees Gold Prize on every stage/difficulty and natively triggers *The Golden Child* achievement.
- **v1.5.4**: Strictly excluded hazard blocks (spikes, bombs, purple/monster, dark/black-hole blocks) from `F5` and `F11` teleport targets, expanded valid coordinate bounds for Babel / Axis Mundi tall towers, and restored full 20/20 patron dialogue flags + 0 death flags on `F9`.
- **v1.5.2**: Added `F11` (*⚠️ Late-game spoiler*) to teleport your climbing companion/partner (`MapManager + 0x3C2AC` NPC list or `Player[1]` in Co-op) to an adjacent safe block next to Vincent or directly onto the Goal tile, without ever touching bosses/monsters.
- **v1.4.1 (Critical Stability Fix)**: Fixed the root cause of `0x2CE831` crashes & save corruption (`SaveData + 0x44D8` was the Pillows/Retries counter, not Score!). `F6` now writes Gold Prize (`prize = 3`) + `99,999` score directly to the official Stage Record tables (`0x44E4` & `0x3280`) and auto-heals corrupted pillows from older versions. Added strict pointer/bounds/NaN validation, Title Screen write guard (`is_save_loaded`), safe solid-block targeting for `F5`, `FlushInstructionCache`, single-instance mutex, and async audio beeps.
- **v1.3.2**: Added `EN / ES` language toggle, one-click `Anti-Crash` toggle (`DrawSprite` guard + 2-Core CPU affinity + Above Normal priority), and made `F9` safer (clears only the 5 death flags without modifying future-night dialogue flags).
- **v1.2.5**: Added collapsible floating in-game overlay (`INSERT`/`F10`), `F9`, fixed `PUZZLE_SCORE_OFF` (`0x16C`), `DrawSprite` guard, and 4-core affinity.
- **v1.0.2**: Added 1.2s anti-crash cooldown on `F5` and goal-state guard.
- **v1.0.1**: Switched global hotkeys to Windows' official `RegisterHotKey` API and removed `.bat` wrapper from release zip.
- **v1.0.0**: Initial release.

## Antivirus / VirusTotal Note

Game trainers use standard Windows memory APIs (`ReadProcessMemory` / `WriteProcessMemory`) to read and modify game values in RAM. Some heuristic scanners may occasionally flag trainers as false positives — the entire script is plain-text open-source Python in this repository so you can inspect every single line yourself.

## Disclaimer

For **single-player / offline use only**. Still in beta/testing — use at your own risk and back up your save files.

## License

MIT License — see [LICENSE](LICENSE).
