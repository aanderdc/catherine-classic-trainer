# Catherine Classic - In-Game Overlay Trainer (Teleport, Gold, Karma & Save Patrons)

A lightweight, standalone Python in-game overlay trainer/mod for **Catherine Classic (Steam / PC)** — **no Cheat Engine required**.

## Features

- **Collapsible Floating In-Game Overlay (`INSERT` / `F10` or click `▲ / ▼`)**: Stays on top of the game (use Borderless/Windowed mode), draggable, non-focus-stealing (`WS_EX_NOACTIVATE`), with clickable buttons AND global hotkeys.
- **Teleport to Goal (`F5`)**: Safely climbs loaded tower chunks and teleports Vincent straight onto the stage's Goal tile (+ Gold score automatically). Includes anti-crash cooldown & safe hop ceiling.
- **Instant Gold Score (`F6`)**: Sets the current stage score to `150,000` to guarantee a Gold Prize.
- **Live Karma Meter (`F7` / `F8`)**: Displays your exact Karma value (`0–255`, Chaos / Neutral / Order) with a live visual bar and lets you shift it anytime:
  - `F7` → `+15` toward **Order (Blue)**
  - `F8` → `-15` toward **Chaos (Red)**
- **Save All Secondary Characters (`F9`)**: Marks all 20 key Stray Sheep bar/landing dialogues as completed and clears all 5 death flags (Todd, Archie, Daniel, Morgan, Justin) so nobody dies and you can unlock their individual survival achievements + *Everyday Hero*.
- **Built-in Stability Fixes**: Automatically applies a `DrawSprite` invalid-pointer guard and limits `Catherine.exe` to 4 CPU cores (`CPU 0–3`) to reduce modern multi-core port crashes.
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
| `F6` | Set stage score to `150,000` (Gold Prize) |
| `F7` | Karma `+15` (Order / Blue) |
| `F8` | Karma `-15` (Chaos / Red) |
| `F9` | Save all 5 secondary characters (marks all 20 bar/landing dialogues + clears death flags) |

## Changelog

- **v1.2.5**: Added collapsible floating in-game overlay (`INSERT`/`F10`, non-focus-stealing, dedicated hotkey thread), `F9` Save All Secondary Characters (Todd/Archie/Daniel/Morgan/Justin + live `X/5` counter), fixed `PUZZLE_SCORE_OFF` (`0x16C`), added `DrawSprite` invalid-pointer guard, and automatic 4-core CPU affinity limit.
- **v1.0.2**: Added 1.2s anti-crash cooldown on `F5` and goal-state guard.
- **v1.0.1**: Switched global hotkeys to Windows' official `RegisterHotKey` API and removed `.bat` wrapper from release zip.
- **v1.0.0**: Initial release.

## Antivirus / VirusTotal Note

Game trainers use standard Windows memory APIs (`ReadProcessMemory` / `WriteProcessMemory`) to read and modify game values in RAM. Some heuristic scanners may occasionally flag trainers as false positives — the entire script is plain-text open-source Python in this repository so you can inspect every single line yourself.

## Disclaimer

For **single-player / offline use only**. Use at your own risk and back up your save files if desired.

## License

MIT License — see [LICENSE](LICENSE).
