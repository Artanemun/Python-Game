# 🎮 Neon Descent (ژرفای نئون)

**A turn-based roguelike dungeon crawler for the web, powered by pure Python (Flask) — with a dark, neon arcade UI, Persian/RTL support, and a canvas renderer.**

> Persian version: **[README.fa.md](README.fa.md)**

---

## ✨ Features

- 🗺️ **Procedural dungeons** — BSP partitioning, rooms + corridors, regenerated every run
- 👁️ **Fog of war** — recursive shadowcasting field-of-view (8 octants)
- 🧠 **Enemy AI** — BFS pathfinding, aggro triggers, boss guards on the stairs
- ⚔️ **Turn-based combat** — critical hits, armor defense, 8 monster types
- 🐉 **Two bosses** — the Lich King (floor 3) and the Neon Dragon (floor 5)
- 📈 **RPG progression** — XP, levels, stat growth, weapons, armor, gems, potions
- 🏆 **Server-side leaderboard** persisted to `leaderboard.json`
- 🎨 **Dark neon UI** — fully Persian/RTL, responsive, on-screen d-pad for mobile
- 🔊 **Synthesized sound effects** — no assets, generated with WebAudio
- ✨ **Juice** — smooth tile lerping, hit particles, floating damage numbers, screen shake

**Tech:** Python 3 · Flask · vanilla JavaScript (Canvas 2D) · vanilla CSS. No frameworks, no build step.

---

## 🚀 Quick start

### Requirements

- **Python 3.9+** ([python.org](https://www.python.org/downloads/))
- `pip` (bundled with Python)
- Flask is installed automatically if missing (`requirements.txt`)

### ▶ Windows

**Automatic (easiest):**

1. Download / clone this repo.
2. Double-click **`start.bat`**.
3. Your browser opens `http://127.0.0.1:8000` automatically.

> While installing Python, tick **“Add python.exe to PATH”**.

**Manual (PowerShell / CMD):**

```bat
cd path\to\neon-descent
python -m pip install -r requirements.txt
python app.py
```

then open <http://127.0.0.1:8000>.

### 🐧 Linux

**Automatic:**

```bash
chmod +x start.sh      # first time only
./start.sh
```

**Manual:**

```bash
# 1) install python (if needed)
sudo apt install python3 python3-pip      # Ubuntu/Debian
# sudo dnf install python3                # Fedora
# sudo pacman -S python python-pip        # Arch

# 2) get the code and install deps
git clone <your-repo-url>
cd neon-descent
python3 -m pip install -r requirements.txt     # or use a venv:
# python3 -m venv .venv && source .venv/bin/activate

# 3) run
python3 app.py
```

then open <http://127.0.0.1:8000>.

### 📦 Using a virtual environment (recommended)

```bash
python3 -m venv .venv
source .venv/bin/activate     # Linux/macOS  (Windows: .venv\Scripts\activate)
pip install -r requirements.txt
python app.py
```

> Tip: the server host/port can be edited at the bottom of `app.py`
> (`app.run(host="127.0.0.1", port=8000, ...)`). Use `host="0.0.0.0"` to
> allow other devices on your LAN to play.

---

## 🎮 Controls

| Action        | Keys                          |
| ------------- | ----------------------------- |
| Move / Attack | `W A S D` or Arrow keys       |
| Drink potion  | `Q`                           |
| Wait a turn   | `Space`                       |
| Help          | `H`                           |
| Leaderboard   | `L`                           |
| Mobile        | On-screen d-pad or swipe      |

Move **into** an enemy to attack it. Step on the glowing `›` tile to descend.
Reaching floor 5 and defeating the Neon Dragon wins the run.

---

## 🗂️ Project structure

```
├── app.py               # Flask server + JSON API
├── engine.py            # game logic: dungeon gen, FOV, AI, combat
├── templates/index.html # UI shell (Persian/RTL)
├── static/style.css     # dark neon theme
├── static/game.js       # canvas renderer, FX, sound, input
├── start.bat            # one-click launch (Windows)
├── start.sh             # one-click launch (Linux)
├── requirements.txt
├── README.md            # this file (English)
└── README.fa.md         # راهنمای فارسی
```

## 🌐 API

| Method | Route           | Description                          |
| ------ | --------------- | ------------------------------------ |
| GET    | `/`             | Game UI                              |
| POST   | `/api/new`      | Create a new run (sets session cookie) |
| GET    | `/api/state`    | Current run state                    |
| POST   | `/api/action`   `{a,dx,dy}` | Turn: `move` / `wait` / `potion` |
| GET    | `/api/leaderboard` | Top scores                       |
| POST   | `/api/submit`   `{name}`      | Save a finished run's score   |

State (map, monsters, loot) lives **server-side**; each response only reveals
what is inside your field of view.

## 📜 License

MIT — use it, fork it, ship it. Have fun! 🎉
