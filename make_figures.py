"""Takt: the README's figures and table, typeset like a LaTeX paper and drawn from takt.db.

Run `dotnet run` first to build takt.db, then: python make_figures.py [path to takt.db]
Writes docs/figure1_process.svg, docs/figure2_shift.svg, docs/figure3_lost_minutes.svg and docs/table1_verdicts.svg.
"""
import os
import sqlite3
import sys

from matplotlib.patches import Rectangle

import paperfig as pf
from paperfig import BODY, GREY, SMALL, Page

HERE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.join(HERE, "docs")
DB = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "takt.db")
pf.set_salt("takt-mes-monitor")
START = 6 * 60

# Same targets as Program.cs
AVAIL, QUALITY, WORLD = 0.90, 0.95, 0.85


def minute(ts):
    h, m = ts.split(":")
    return int(h) * 60 + int(m) - START


def load():
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    out = []
    for wc in con.execute("SELECT * FROM work_centers ORDER BY id"):
        ev = con.execute("SELECT * FROM production_events WHERE work_center_id=? ORDER BY start_ts", (wc["id"],)).fetchall()
        wo = con.execute("SELECT * FROM work_orders WHERE work_center_id=?", (wc["id"],)).fetchone()
        defects = con.execute("SELECT * FROM defects WHERE work_order_id=? ORDER BY ts", (wo["id"],)).fetchall()
        run = sum(e["duration_min"] for e in ev if e["event_type"] == "RUN")
        good, scrap = sum(e["units_good"] for e in ev), sum(e["units_scrap"] for e in ev)
        a = run / wc["planned_min"]
        perf = wc["ideal_cycle_sec"] * (good + scrap) / 60 / run
        q = good / (good + scrap)
        out.append(dict(code=wc["code"], name=wc["name"], planned=wc["planned_min"], events=ev, wo=wo, defects=defects,
                        a=a, p=perf, q=q, oee=a * perf * q, stalled=wo["status"] == "STALLED",
                        logged=sum(e["duration_min"] for e in ev)))
    con.close()
    return out


def verdict(c):
    if c["stalled"] or c["q"] < QUALITY:
        return "HOLD"
    return "WATCH" if c["a"] < AVAIL or c["oee"] < WORLD else "OK"


def fill(p, x, y, w, h, shade, hatch=None):
    p.ax.add_patch(Rectangle((x, y), w, h, facecolor=shade, edgecolor=pf.INK, lw=pf.LINE, hatch=hatch, joinstyle="miter"))


def figure1():
    W, H = 600, 392
    p = Page(W, H)
    cx, bw, bh = 170, 200, 26
    steps = [
        ("Seed 1 shift", 16, ["3 work centers, 3 work orders, 11 events, 5 defects", "SQLite, rebuilt on every run"]),
        ("Compute metrics in SQL", 72, ["availability, performance, quality and OEE;", "downtime by reason; defects by unit serial"]),
        ("Compare with targets", 128, ["availability 90%, first-pass yield 95%, OEE 85%"]),
    ]
    for label, y, note in steps:
        p.label_box(cx, y, bw, bh, label)
        for i, ln in enumerate(note):
            p.text(300, y + 11 + i * 11.5, ln, SMALL, color=GREY)
    p.arrow([(cx, 42), (cx, 72)])
    p.arrow([(cx, 98), (cx, 128)])
    d1, d2, dw, dh = 200, 270, 190, 46
    p.arrow([(cx, 154), (cx, d1 - dh / 2)])
    p.diamond(cx, d1, dw, dh)
    p.text(cx, d1 + 3.5, "Stalled or low yield", BODY, "center")
    p.arrow([(cx, d1 + dh / 2), (cx, d2 - dh / 2)])
    p.text(cx + 5, d1 + dh / 2 + 14, "no", SMALL)
    p.diamond(cx, d2, dw, dh)
    p.text(cx, d2 + 3.5, "Any other miss", BODY, "center")
    p.arrow([(cx, d2 + dh / 2), (cx, 318)])
    p.text(cx + 5, d2 + dh / 2 + 15, "no", SMALL)
    p.label_box(cx, 318, 80, bh, [("OK", "b")])
    for y, v in ((d1, "HOLD"), (d2, "WATCH")):
        p.arrow([(cx + dw / 2, y), (330, y)])
        p.text(cx + dw / 2 + 8, y - 5, "yes", SMALL)
        p.label_box(370, y - bh / 2, 80, bh, [(v, "b")])
    p.label_box(510, 318, 120, bh, [("out/findings.md", "t")], SMALL)
    p.line([410, 510], [d1, d1])
    p.line([410, 510], [d2, d2])
    p.arrow([(510, d1), (510, 318)])
    p.arrow([(cx + 40, 331), (450, 331)])
    p.caption(370, "Figure 1:", pf.caption_lines("Figure 1:", [("From event log to verdict. Each work center gets 1 verdict "
              "with the reasons attached.", "r")], W))
    return p.save(os.path.join(DOCS, "figure1_process.svg"))


def figure2(cs):
    W, H = 600, 318
    p = Page(W, H)
    x0, k = 84, 492 / 480
    lane, top = 72, 30
    for i, c in enumerate(cs):
        y = top + i * lane
        p.text(24, y + 13, [(c["code"], "b")], BODY)
        p.text(24, y + 25, c["wo"]["wo_number"], SMALL, color=GREY)
        for e in c["events"]:
            x, w = x0 + minute(e["start_ts"]) * k, e["duration_min"] * k
            if e["event_type"] == "RUN":
                rate = e["units_scrap"] / (e["units_good"] + e["units_scrap"])
                fill(p, x, y, w, 26, "#c4c4c4" if rate > 1 - QUALITY else "white")
                p.text(x + w / 2, y + 11, f"{e['units_good']} good", SMALL, "center")
                p.text(x + w / 2, y + 21.5, f"{e['units_scrap']} scrap", SMALL, "center")
            else:
                fill(p, x, y, w, 26, "black")
                p.text(x + w / 2, y - 5, f"{e['reason_code'].lower()}, {e['duration_min']:.0f} min", SMALL, "center")
        gap = c["planned"] - c["logged"]
        if gap > 0:
            x = x0 + c["logged"] * k
            p.box(x, y, gap * k, 26, dashed=True, color=GREY)
            p.text(x + gap * k / 2, y + 16.5, f"stalled: no events for {gap:.0f} min", SMALL, "center", color=GREY)
        for d in c["defects"]:
            x = x0 + minute(d["ts"]) * k
            p.line([x, x], [y + 26, y + 35], lw=pf.HEAVY)
        if c["defects"]:
            a, b = c["defects"][0], c["defects"][-1]
            p.text(x0 + (minute(a["ts"]) + minute(b["ts"])) / 2 * k, y + 46,
                   f"{len(c['defects'])} defects traced by unit serial", SMALL, "center", color=GREY)
    ay = top + 3 * lane - 22
    p.line([x0, x0 + 480 * k], [ay, ay])
    for h in range(0, 9):
        x = x0 + h * 60 * k
        p.line([x, x], [ay, ay + 4])
        p.text(x, ay + 15, f"{6 + h:02d}:00", SMALL, "center")
    p.caption(ay + 40, "Figure 2:", pf.caption_lines("Figure 2:", [("The synthetic shift, drawn from the event log. White "
              "blocks are production, black blocks are logged downtime, and grey blocks are production with more than "
              "5% scrap. Ticks under ASSY-02 mark defects.", "r")], W))
    return p.save(os.path.join(DOCS, "figure2_shift.svg"))


def figure3(cs):
    rows = {}
    for c in cs:
        for e in c["events"]:
            if e["event_type"] == "DOWN":
                rows.setdefault(e["reason_code"].capitalize(), [0, c["code"]])[0] += e["duration_min"]
    bars = [(r, m, code, False) for r, (m, code) in sorted(rows.items(), key=lambda kv: -kv[1][0])]
    bars += [("No events logged", c["planned"] - c["logged"], c["code"], True) for c in cs if c["planned"] > c["logged"]]
    W, H = 600, 40 + 26 * len(bars) + 62
    p = Page(W, H)
    x0, k = 140, 330 / 300
    y = 16
    for name, m, code, gap in bars:
        if gap:
            y += 8
        p.text(x0 - 8, y + 12, name, BODY, "right")
        if gap:
            p.box(x0, y, m * k, 16, dashed=True)
        else:
            fill(p, x0, y, m * k, 16, "#8c8c8c")
        p.text(x0 + m * k + 7, y + 12, f"{m:.0f} min, {code}", BODY)
        y += 26
    p.line([x0, x0], [10, y - 4])
    p.caption(y + 20, "Figure 3:", pf.caption_lines("Figure 3:", [("Minutes lost in the shift. Solid bars are the report's "
              "downtime Pareto. The dashed bar is the stall at TEST-03, which has no DOWN event and so falls outside "
              "the Pareto.", "r")], W))
    return p.save(os.path.join(DOCS, "figure3_lost_minutes.svg"))


def table1(cs):
    W = 600
    rows = []
    for c in cs:
        why = []
        if c["stalled"]:
            why.append("work order stalled")
        if c["a"] < AVAIL:
            why.append("availability under 90%")
        if c["q"] < QUALITY:
            why.append("first-pass yield under 95%")
        if c["oee"] < WORLD:
            why.append("OEE under 85%")
        cells = [c["code"]] + [f"{c[m]:.0%}" for m in ("a", "p", "q", "oee")]
        rows.append([pf.cell(t, 90) for t in cells] + [[[(verdict(c), "b")]], pf.cell("; ".join(why) or "within targets", 160)])
    return pf.table(os.path.join(DOCS, "table1_verdicts.svg"), "Table 1:",
                    [("Shift metrics and support verdicts. OEE is availability times performance times quality.", "r")],
                    ["Work center", "Avail.", "Perf.", "Quality", "OEE", "Verdict", "Reasons"], rows,
                    [30, 110, 160, 210, 268, 318, 385], W)


if __name__ == "__main__":
    centers = load()
    for made in (figure1(), figure2(centers), figure3(centers), table1(centers)):
        print(os.path.relpath(made, HERE))
