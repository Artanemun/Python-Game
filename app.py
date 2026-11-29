# -*- coding: utf-8 -*-
"""Neon Descent — Flask web server for the roguelike game."""
import json
import os
import secrets
import time

from flask import Flask, jsonify, render_template, request

import engine

BASE = os.path.dirname(os.path.abspath(__file__))
LB_FILE = os.path.join(BASE, "leaderboard.json")
MAX_GAMES = 400

app = Flask(__name__)
GAMES = {}


def _sid():
    return request.cookies.get("sid")


def _my_game():
    sid = _sid()
    if sid:
        return GAMES.get(sid)
    return None


def public(st):
    vis = st["visible"]
    return {
        "w": engine.W, "h": engine.H,
        "map": st["map"], "seen": st["seen"], "visible": st["visible"],
        "player": {
            "px": st["px"], "py": st["py"], "hp": st["hp"], "max_hp": st["max_hp"],
            "atk": st["atk"], "def": st["def"], "level": st["level"],
            "xp": st["xp"], "xp_need": st["xp_need"], "gold": st["gold"],
            "potion": st["potion"], "kills": st["kills"], "depth": st["depth"],
            "score": st["score"],
        },
        "monsters": [m for m in st["monsters"] if m["hp"] > 0 and vis[m["y"]][m["x"]]],
        "items": [i for i in st["items"] if vis[i["y"]][i["x"]]],
        "stairs": st["stairs"],
        "log": st["log"][-40:],
        "dead": st["dead"], "won": st["won"],
        "max_depth": engine.MAX_DEPTH,
    }


# ------------------------------------------------------------------ routes
@app.get("/")
def index():
    return render_template("index.html")


@app.post("/api/new")
def api_new():
    st = engine.new_game()
    if len(GAMES) > MAX_GAMES:
        GAMES.clear()
    sid = secrets.token_hex(8)
    st["created"] = time.time()
    GAMES[sid] = st
    resp = jsonify(public(st))
    resp.set_cookie("sid", sid, httponly=True, samesite="Lax", max_age=60 * 60 * 8)
    return resp


@app.get("/api/state")
def api_state():
    st = _my_game()
    if not st:
        return jsonify({"error": "no_game"}), 404
    return jsonify(public(st))


@app.post("/api/action")
def api_action():
    st = _my_game()
    if not st:
        return jsonify({"error": "no_game"}), 404
    data = request.get_json(silent=True) or {}
    if not engine.allow_new(st):
        return jsonify({"state": public(st), "events": []})
    events = engine.action(st, data)
    return jsonify({"state": public(st), "events": events})


def _load_lb():
    try:
        with open(LB_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, list) else []
    except Exception:
        return []


def _save_lb(data):
    try:
        with open(LB_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except OSError:
        pass


@app.get("/api/leaderboard")
def api_leaderboard():
    return jsonify(_load_lb()[:15])


@app.post("/api/submit")
def api_submit():
    st = _my_game()
    if not st or (not st["dead"] and not st["won"]):
        return jsonify({"error": "not_finished"}), 400
    if st.get("_submitted"):
        return jsonify({"error": "already"}), 400
    name = (request.get_json(silent=True) or {}).get("name") or "بی‌نام"
    name = str(name)[:16]
    st["_ts"] = int(time.time() * 1000)
    lb = _load_lb()
    lb.append({
        "name": name,
        "score": int(st["score"]),
        "depth": int(st["depth"]),
        "level": int(st["level"]),
        "kills": int(st["kills"]),
        "won": bool(st["won"]),
        "ts": st["_ts"],
    })
    lb.sort(key=lambda e: e["score"], reverse=True)
    lb = lb[:20]
    _save_lb(lb)
    st["_submitted"] = True
    rank = next((i for i, e in enumerate(lb) if e.get("ts") == st["_ts"]), None)
    return jsonify({"ok": True, "rank": (rank + 1) if rank is not None else None,
                    "board": lb[:15]})


if __name__ == "__main__":
    print(">>> Neon Descent running on http://127.0.0.1:8000")
    app.run(host="127.0.0.1", port=8000, debug=False, threaded=True)
