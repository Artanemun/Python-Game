# -*- coding: utf-8 -*-
"""Neon Descent — roguelike game engine (pure Python, no deps)."""
import random
from collections import deque

W, H = 60, 36
WALL, FLOOR, STAIR = 0, 1, 2
FOV_R = 9
MIN_W, MIN_H = 10, 8
MAX_DEPTH = 5
DIRS4 = [(0, -1), (1, 0), (0, 1), (-1, 0)]
rng = random.Random()

BESTIARY = {
    "slime":    {"name": "اسلایم",      "hp": 6,  "atk": 2, "def": 0, "xp": 8,   "color": "#4dff9f", "glyph": "S"},
    "bat":      {"name": "خفاش نئونی",  "hp": 7,  "atk": 3, "def": 0, "xp": 10,  "color": "#b07bff", "glyph": "B"},
    "goblin":   {"name": "گابلین",      "hp": 12, "atk": 4, "def": 1, "xp": 16,  "color": "#8cff66", "glyph": "G"},
    "skeleton": {"name": "اسکلت جنگی",  "hp": 17, "atk": 5, "def": 1, "xp": 24,  "color": "#e6e6ff", "glyph": "K"},
    "orc":      {"name": "اورک خون‌خوار","hp": 26, "atk": 7, "def": 2, "xp": 36,  "color": "#2ecc71", "glyph": "O"},
    "wraith":   {"name": "راث",         "hp": 22, "atk": 8, "def": 2, "xp": 42,  "color": "#66d9ff", "glyph": "W"},
    "litch":    {"name": "لیچ پادشاه",  "hp": 46, "atk": 8, "def": 2, "xp": 110, "color": "#ff7bd5", "glyph": "\u265b", "boss": True},
    "dragon":   {"name": "اژدهای نئون", "hp": 95, "atk": 12, "def": 4, "xp": 260, "color": "#ff5252", "glyph": "\u2605", "boss": True},
}

SPAWN = {
    1: ["slime"] * 4 + ["bat"] * 3,
    2: ["slime"] * 2 + ["goblin"] * 4 + ["bat"] * 3,
    3: ["goblin"] * 3 + ["skeleton"] * 4 + ["wraith"] * 1,
    4: ["skeleton"] * 3 + ["orc"] * 3 + ["wraith"] * 3,
    5: ["orc"] * 3 + ["wraith"] * 4 + ["skeleton"] * 2,
}


# ------------------------------------------------------------------ helpers
def _log(st, text, color="#b9b9e0"):
    st["log"].append({"t": text, "c": color})
    if len(st["log"]) > 60:
        del st["log"][: len(st["log"]) - 60]


def _ev(st, typ, **kw):
    e = {"type": typ}
    e.update(kw)
    st["_events"].append(e)


def _inside(x, y):
    return 0 <= x < W and 0 <= y < H


# ------------------------------------------------------------------ BSP map
def _split_rect(r, d=0):
    x, y, w, h = r
    can_lr = w >= 2 * MIN_W
    can_tb = h >= 2 * MIN_H
    if d >= 5 or not (can_lr or can_tb):
        return [r]
    split_lr = (rng.random() < 0.5) if (can_lr and can_tb) else can_lr
    if split_lr:
        cut = rng.randint(MIN_W, w - MIN_W)
        return _split_rect((x, y, cut, h), d + 1) + _split_rect((x + cut, y, w - cut, h), d + 1)
    cut = rng.randint(MIN_H, h - MIN_H)
    return _split_rect((x, y, w, cut), d + 1) + _split_rect((x, y + cut, w, h - cut), d + 1)


def _carve_room(grid, rx, ry, rw, rh):
    for yy in range(ry, ry + rh):
        for xx in range(rx, rx + rw):
            grid[yy][xx] = FLOOR


def _carve_corridor(grid, a, b):
    if rng.random() < 0.5:
        for xx in range(min(a[0], b[0]), max(a[0], b[0]) + 1):
            grid[a[1]][xx] = FLOOR
        for yy in range(min(a[1], b[1]), max(a[1], b[1]) + 1):
            grid[yy][b[0]] = FLOOR
    else:
        for yy in range(min(a[1], b[1]), max(a[1], b[1]) + 1):
            grid[yy][a[0]] = FLOOR
        for xx in range(min(a[0], b[0]), max(a[0], b[0]) + 1):
            grid[b[1]][xx] = FLOOR


# ------------------------------------------------------------------ FOV
_OCT = [(1, 0, 0, 1), (0, 1, 1, 0), (0, -1, 1, 0), (-1, 0, 0, 1),
        (-1, 0, 0, -1), (0, -1, -1, 0), (0, 1, -1, 0), (1, 0, 0, -1)]


def _blocks(grid, x, y):
    if not _inside(x, y):
        return True
    return grid[y][x] == WALL


def _cast_light(grid, vis, cx, cy, row, start, end, radius, xx, xy, yx, yy):
    """Recursive shadowcasting for one octant (classic roguelike algorithm)."""
    if start < end:
        return
    new_start = 0.0
    for j in range(row, radius + 1):
        dx, dy = -j - 1, -j
        blocked = False
        while dx <= 0:
            dx += 1
            X = cx + dx * xx + dy * xy
            Y = cy + dx * yx + dy * yy
            l_slope = (dx - 0.5) / (dy + 0.5)
            r_slope = (dx + 0.5) / (dy - 0.5)
            if start < r_slope:
                continue
            if end > l_slope:
                break
            if _inside(X, Y) and dx * dx + dy * dy <= radius * radius:
                vis[Y][X] = True
            if blocked:
                if _blocks(grid, X, Y):
                    new_start = r_slope
                    continue
                blocked = False
                start = new_start
            else:
                if _blocks(grid, X, Y) and j < radius:
                    blocked = True
                    _cast_light(grid, vis, cx, cy, j + 1, start, l_slope,
                                radius, xx, xy, yx, yy)
                    new_start = r_slope
        if blocked:
            break


def _compute_fov(grid, px, py):
    vis = [[False] * W for _ in range(H)]
    vis[py][px] = True
    for xx, xy, yx, yy in _OCT:
        _cast_light(grid, vis, px, py, 1, 1.0, 0.0, FOV_R, xx, xy, yx, yy)
    return vis


# ------------------------------------------------------------------ pathfinding
def _next_step(grid, sx, sy, gx, gy, occupied):
    if (sx, sy) == (gx, gy):
        return None
    q = deque([(sx, sy)])
    prev = {(sx, sy): None}
    while q:
        x, y = q.popleft()
        for dx, dy in DIRS4:
            nx, ny = x + dx, y + dy
            if not _inside(nx, ny) or (nx, ny) in prev:
                continue
            if grid[ny][nx] == WALL:
                continue
            if (nx, ny) != (gx, gy) and (nx, ny) in occupied:
                continue
            prev[(nx, ny)] = (x, y)
            if (nx, ny) == (gx, gy):
                cur = (nx, ny)
                while prev[cur] != (sx, sy):
                    cur = prev[cur]
                return cur
            q.append((nx, ny))
    return None


# ------------------------------------------------------------------ build
def _make_monster(st, kind, x, y, depth):
    b = BESTIARY[kind]
    boss = b.get("boss", False)
    scale = 1 + 0.16 * (depth - 1)
    hp = int(b["hp"] * scale) if not boss else b["hp"]
    atk = b["atk"] + (min(3, depth - 1) if not boss else 0)
    st["_next_id"] += 1
    return {"id": st["_next_id"], "kind": kind, "name": b["name"], "x": x, "y": y,
            "hp": hp, "max_hp": hp, "atk": atk, "def": b["def"],
            "color": b["color"], "glyph": b["glyph"], "boss": boss,
            "xp": int(b["xp"] * scale), "aggro": False}


def _free_spot(rooms, grid, taken, px, py, min_dist=4):
    for _ in range(200):
        r = rng.choice(rooms)
        x = rng.randint(r[0], r[0] + r[2] - 1)
        y = rng.randint(r[1], r[1] + r[3] - 1)
        if grid[y][x] != FLOOR:
            continue
        if (x, y) in taken:
            continue
        if abs(x - px) + abs(y - py) < min_dist:
            continue
        return x, y
    return None


def _generate(st, depth):
    grid = [[WALL] * W for _ in range(H)]
    rooms = []
    for (x, y, w, h) in _split_rect((1, 1, W - 2, H - 2)):
        rw = rng.randint(5, max(5, w - 4))
        rh = rng.randint(4, max(4, h - 5))
        rx = x + rng.randint(1, max(1, w - rw - 1))
        ry = y + rng.randint(1, max(1, h - rh - 1))
        _carve_room(grid, rx, ry, rw, rh)
        rooms.append((rx, ry, rw, rh))
    centers = [(r[0] + r[2] // 2, r[1] + r[3] // 2) for r in rooms]
    for i in range(1, len(centers)):
        _carve_corridor(grid, centers[i - 1], centers[i])
    for _ in range(len(rooms) // 3):
        a, b = rng.sample(centers, 2)
        _carve_corridor(grid, a, b)

    st["map"] = grid
    st["depth"] = depth
    st["seen"] = [[False] * W for _ in range(H)]
    st["visible"] = [[False] * W for _ in range(H)]
    st["monsters"] = []
    st["items"] = []
    st["_next_id"] = st.get("_next_id", 1) or 1

    sx, sy = centers[0]
    st["px"], st["py"] = sx, sy
    taken = {(sx, sy)}

    # stairs in farthest room (guarded by bosses on 3 & 5)
    far = max(centers[1:] or centers, key=lambda c: abs(c[0] - sx) + abs(c[1] - sy))
    if depth < MAX_DEPTH:
        grid[far[1]][far[0]] = STAIR
        st["stairs"] = {"x": far[0], "y": far[1]}
    else:
        st["stairs"] = None

    # monsters
    pool = random.Random(depth * 999)
    kinds = SPAWN[min(depth, 5)][:]
    pool.shuffle(kinds)
    count = 3 + depth + pool.randint(0, 2)
    monsters = []
    for k in kinds[:count]:
        spot = _free_spot(rooms[1:] or rooms, grid, taken, sx, sy)
        if not spot:
            continue
        taken.add(spot)
        monsters.append(_make_monster(st, k, spot[0], spot[1], depth))
    if depth == 3:
        monsters.append(_make_monster(st, "litch", far[0], far[1], depth))
        taken.add(far)
        _log(st, "⏳ لیچ پادشاه، نگهبان طبقه‌ی سوم است!", "#ff7bd5")
    if depth == 5:
        monsters.append(_make_monster(st, "dragon", far[0], far[1], depth))
        taken.add(far)
        _log(st, "🐉 اژدهای نئون در انتظارت است…", "#ff5252")
    st["monsters"] = monsters

    # items
    loot = ["potion", "potion", "gold", "gold", "gold"]
    if depth >= 2:
        loot.append("armor")
        loot.append("gold")
    if depth >= 1:
        loot.append("sword")
    if depth >= 3:
        loot.append("gem")
        loot.append("potion")
    for kind in loot:
        spot = _free_spot(rooms[1:] or rooms, grid, taken | {(st["stairs"] or {"x": 0, "y": 0})["x"],
                          (st["stairs"] or {"x": 0, "y": 0})["y"]}, sx, sy, min_dist=2)
        if not spot:
            continue
        taken.add(spot)
        amount = {"gold": rng.randint(12, 22) * depth, "gem": 15 * depth}.get(kind, 1)
        st["_next_id"] += 1
        st["items"].append({"id": st["_next_id"], "type": kind, "x": spot[0], "y": spot[1],
                            "amount": amount})


# ------------------------------------------------------------------ combat
def _dmg(atk, defense, crit=0.12):
    roll = rng.randint(max(1, atk - 1), atk + 1)
    is_crit = rng.random() < crit
    if is_crit:
        roll *= 2
    return max(1, roll - defense), is_crit


def _gain_xp(st, amount):
    if st["won"] or st["dead"]:
        return
    st["xp"] += amount
    while st["xp"] >= st["xp_need"]:
        st["xp"] -= st["xp_need"]
        st["level"] += 1
        st["xp_need"] = 20 + (st["level"] - 1) ** 2 * 10
        st["max_hp"] += 8
        st["hp"] = st["max_hp"]
        st["atk"] += 1
        if st["level"] % 2 == 0:
            st["def"] += 1
        _log(st, "⭐ لول بالا رفتی! کامل شفا گرفتی.", "#ffd166")
        _ev(st, "levelup")


def _recalc(st):
    st["score"] = st["gold"] * 2 + st["xp_total"] * 3 + st["kills"] * 15 + (st["depth"] - 1) * 400


def new_game():
    st = {
        "px": 0, "py": 0, "hp": 34, "max_hp": 34, "atk": 4, "def": 0,
        "level": 1, "xp": 0, "xp_need": 22, "xp_total": 0, "gold": 0,
        "potion": 3, "kills": 0, "depth": 1, "score": 0, "turn": 0,
        "dead": False, "won": False, "monsters": [], "items": [],
        "log": [], "seen": None, "visible": None, "_events": [],
        "_next_id": 1, "created": 0,
    }
    st["_events"] = []
    _generate(st, 1)
    _log(st, "به ژرفای نئون خوش آمدی، جنگجو…", "#4dff9f")
    _log(st, "گنج‌ها را جمع کن و پله‌ها را پیدا کن.", "#8b8bb3")
    _recalc(st)
    _recalc_fov(st)
    return st


def _recalc_fov(st):
    st["visible"] = _compute_fov(st["map"], st["px"], st["py"])
    for y in range(H):
        sv, vv = st["seen"][y], st["visible"][y]
        for x in range(W):
            if vv[x]:
                sv[x] = True


# ------------------------------------------------------------------ turn logic
def _monster_at(st, x, y):
    for m in st["monsters"]:
        if m["hp"] > 0 and m["x"] == x and m["y"] == y:
            return m
    return None


def _player_move(st, dx, dy):
    nx, ny = st["px"] + dx, st["py"] + dy
    if not _inside(nx, ny) or st["map"][ny][nx] == WALL:
        _ev(st, "bump")
        return False
    m = _monster_at(st, nx, ny)
    if m:
        dmg, crit = _dmg(st["atk"], m["def"])
        m["hp"] -= dmg
        _ev(st, "hit", x=nx, y=ny, dmg=dmg, crit=crit, color=m["color"], name=m["name"])
        if m["hp"] <= 0:
            st["kills"] += 1
            st["_events"].append({"type": "kill", "x": nx, "y": ny, "name": m["name"]})
            _log(st, f"⚔ {m['name']} نابود شد (+{m['xp']} تجربه)", "#4dff9f")
            if m.get("boss") and m["kind"] == "dragon":
                st["won"] = True
                _log(st, "🏆 اژدها شکست خورد! ژرفای نئون نجات یافت!", "#ffd166")
                _ev(st, "won")
            elif m.get("boss"):
                _log(st, "👑 شکست پادشاه تاریکی! راه باز شد.", "#ff7bd5")
            if rng.random() < 0.55:
                st["items"].append({"id": st["_next_id"], "type": "gold", "x": nx, "y": ny,
                                     "amount": rng.randint(8, 20) * st["depth"]})
                st["_next_id"] += 1
            _gain_xp(st, m["xp"])
            st["xp_total"] += m["xp"]
        return True
    st["px"], st["py"] = nx, ny
    # auto pick up / stairs
    for it in list(st["items"]):
        if it["x"] == nx and it["y"] == ny:
            _pick(st, it)
    if st["map"][ny][nx] == STAIR and not st["dead"] and not st["won"]:
        _descend(st)
    return True


def _pick(st, it):
    t = it["type"]
    st["items"].remove(it)
    if t == "gold":
        st["gold"] += it["amount"]
        _log(st, f"🪙 {it['amount']} طلا برداشتی", "#ffd166")
        _ev(st, "pick", kind=t, amount=it["amount"])
    elif t == "potion":
        st["potion"] += 1
        _log(st, "🧪 یک معجون شفا پیدا کردی", "#ff2e88")
        _ev(st, "pick", kind=t)
    elif t == "sword":
        bonus = 2 if it["amount"] > 1 else 1
        st["atk"] += bonus
        _log(st, f"🗡 شمشیر نئونی! حمله +{bonus}", "#66d9ff")
        _ev(st, "pick", kind=t)
    elif t == "armor":
        if st["def"] < 7:
            st["def"] += 1
            _log(st, "🛡 زره تقویت شد! دفاع +1", "#b07bff")
        else:
            st["gold"] += 40
            _log(st, "🛡 زره فروخته شد (+۴۰ طلا)", "#ffd166")
        _ev(st, "pick", kind=t)
    elif t == "gem":
        _gain_xp(st, it["amount"])
        st["xp_total"] += it["amount"]
        _log(st, f"💎 الماس تجربه: +{it['amount']} XP", "#4dff9f")
        _ev(st, "pick", kind=t)
    _recalc(st)


def _descend(st):
    d = st["depth"] + 1
    _ev(st, "stairs")
    _generate(st, d)
    _recalc_fov(st)
    _log(st, f"⬇ وارد طبقه‌ی {d} شدی", "#66d9ff")
    st["hp"] = min(st["max_hp"], st["hp"] + 6)
    _recalc(st)


def _drink(st):
    if st["potion"] <= 0:
        _log(st, "معجونی نداری!", "#ff5252")
        _ev(st, "bump")
        return
    if st["hp"] >= st["max_hp"]:
        _log(st, "خونت پره، صرفه‌جویی کن.", "#8b8bb3")
        _ev(st, "bump")
        return
    st["potion"] -= 1
    heal = max(6, int(st["max_hp"] * 0.45))
    st["hp"] = min(st["max_hp"], st["hp"] + heal)
    _log(st, f"🧪 {heal} خون شفا گرفتی", "#4dff9f")
    _ev(st, "heal", amount=heal)


def _monsters_turn(st):
    occupied = {(m["x"], m["y"]) for m in st["monsters"] if m["hp"] > 0}
    for m in list(st["monsters"]):
        if st["dead"] or st["won"]:
            break
        if m["hp"] <= 0:
            continue
        dist = abs(m["x"] - st["px"]) + abs(m["y"] - st["py"])
        if not m["aggro"]:
            if dist <= 9 and st["visible"][m["y"]][m["x"]]:
                m["aggro"] = True
                if m.get("boss"):
                    _log(st, f"🔥 {m['name']} تو را دید!", m["color"])
            else:
                continue
        if dist == 1:
            dmg, crit = _dmg(m["atk"], st["def"], crit=0.1)
            st["hp"] -= dmg
            _ev(st, "hurt", dmg=dmg, crit=crit, from_=m["name"], x=m["x"], y=m["y"])
            if st["hp"] <= 0:
                st["hp"] = 0
                st["dead"] = True
                _log(st, f"💀 {m['name']} تو را کشت…", "#ff5252")
                _ev(st, "dead")
        else:
            occupied.discard((m["x"], m["y"]))
            step = _next_step(st["map"], m["x"], m["y"], st["px"], st["py"], occupied)
            if step:
                m["x"], m["y"] = step
                occupied.add(step)


def action(st, data):
    """Run one player action, then monster turns. Returns list of events."""
    if st["dead"] or st["won"]:
        return []
    st["_events"] = []
    a = data.get("a")
    if a in ("move", "attack"):
        _player_move(st, int(data.get("dx", 0)), int(data.get("dy", 0)))
    elif a == "wait":
        _ev(st, "wait")
    elif a == "potion":
        _drink(st)
    else:
        return []

    if not st["dead"] and not st["won"]:
        _monsters_turn(st)
    st["turn"] += 1
    _recalc_fov(st)
    _recalc(st)
    return st["_events"]


def allow_new(st):
    return not st["dead"] and not st["won"]
