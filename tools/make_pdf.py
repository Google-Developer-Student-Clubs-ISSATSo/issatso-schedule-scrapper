import re
from collections import Counter
from reportlab.lib.pagesizes import A4, landscape
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor, white, Color
from reportlab.platypus import Paragraph
from reportlab.lib.styles import ParagraphStyle

import sys, json, datetime as dt
from collections import defaultdict
if len(sys.argv) != 3:
    raise SystemExit("usage: python make_pdf.py <week.json> <out.pdf>")
JSON_IN, OUT = sys.argv[1], sys.argv[2]
W, H = landscape(A4)
M = 28
NAVY, TEAL, SLATE, MUTED, LINE, BG = HexColor("#0F172A"), HexColor("#0D9488"), HexColor("#334155"), HexColor("#64748B"), HexColor("#E2E8F0"), HexColor("#F8FAFC")
BLOC_COL = {"A":"#7C3AED","B":"#2563EB","F":"#0891B2","G":"#059669","H":"#CA8A04","I":"#EA580C","J":"#DB2777","K":"#4F46E5","L":"#0D9488","M":"#475569"}

def short(r):
    if r.startswith("Amphi:"):
        return "Amphi " + r.split(":", 1)[1].split()[0].title()
    return r

data = json.load(open(JSON_IN, encoding="utf-8"))
mon = dt.date.fromisoformat(data["week"]["monday"]); fri = dt.date.fromisoformat(data["week"]["friday"])
if mon.month == fri.month:
    RANGE_LONG = f"Monday {mon.day} to Friday {fri.day} {fri:%B %Y}"
    RANGE_SHORT = f"{mon.day} - {fri.day} {fri:%B %Y}"
else:
    RANGE_LONG = f"Monday {mon.day} {mon:%B} to Friday {fri.day} {fri:%B %Y}"
    RANGE_SHORT = f"{mon.day} {mon:%b} - {fri.day} {fri:%b %Y}"
days = []
for name, info in data["days"].items():
    date = dt.date.fromisoformat(info["date"]); sessions = []
    for sid in ["S1", "S2", "S3", "S4", "S5", "S6"]:
        e = info[sid]; blocs = defaultdict(list)
        for r in e["free"]:
            blocs[r[0]].append(short(r))
        sessions.append({"s": sid, "time": e["time"].replace("-", " - "), "count": e["free_count"], "blocs": sorted(blocs.items())})
    days.append({"name": name, "date": date, "day": date.day, "sessions": sessions})
assert len(days) == 5 and all(len(d["sessions"]) == 6 for d in days)

allc = [s["count"] for d in days for s in d["sessions"]]
lo, hi = min(allc), max(allc)

def heat(n):
    t = (n - lo) / max(1, hi - lo)
    a, b = (0xFD, 0xE6, 0x8A), (0x0F, 0x76, 0x6E)
    return Color(*[(a[i] + (b[i] - a[i]) * t) / 255 for i in range(3)]), t

def count_col(n):
    return HexColor("#B45309") if n < 25 else (HexColor("#0F766E") if n < 50 else HexColor("#15803D"))

c = canvas.Canvas(OUT, pagesize=(W, H))
c.setTitle(f"Free classrooms - ISSATSo - {RANGE_SHORT}")
c.setAuthor("ISSATSo schedule export")
TOTAL = 1 + len(days)

def footer(n):
    c.setFont("Helvetica", 7.5); c.setFillColor(MUTED)
    c.drawString(M, 16, f"ISSATSo  |  Free classrooms  |  {RANGE_SHORT}")
    c.drawRightString(W - M, 16, f"{n} / {TOTAL}")

def para(text, size, color="#334155", bold=False, w=100, lead=None):
    st = ParagraphStyle("p", fontName="Helvetica-Bold" if bold else "Helvetica", fontSize=size, leading=lead or size * 1.25, textColor=HexColor(color))
    p = Paragraph(text, st); _, h = p.wrap(w, 1000); return p, h

# ---------- page 1: overview ----------
c.setFillColor(NAVY); c.rect(0, H - 108, W, 108, stroke=0, fill=1)
c.setFillColor(TEAL); c.rect(0, H - 108, W, 4, stroke=0, fill=1)
c.setFillColor(white); c.setFont("Helvetica-Bold", 30); c.drawString(M, H - 58, "Free Classrooms")
c.setFont("Helvetica", 13); c.setFillColor(HexColor("#99F6E4"))
c.drawString(M, H - 80, f"ISSATSo   |   {RANGE_LONG}")
c.setFont("Helvetica", 9.5); c.setFillColor(HexColor("#CBD5E1"))
c.drawString(M, H - 97, "Rooms with no class in each session, sessions S1 to S6. Details for every day on the next pages.")

# heatmap
gx, gy_top = M, H - 108 - 26
lab_w, cw, hh, rh = 92, 86, 30, 50
c.setFillColor(NAVY); c.setFont("Helvetica-Bold", 11); c.drawString(gx, gy_top, "Free rooms per session")
top = gy_top - 12
for i, d in enumerate(days):
    x = gx + lab_w + i * cw
    c.setFillColor(SLATE); c.setFont("Helvetica-Bold", 10); c.drawCentredString(x + cw / 2, top - 13, d["name"])
    c.setFont("Helvetica", 8); c.setFillColor(MUTED); c.drawCentredString(x + cw / 2, top - 24, f"{d['date']:%d %b}")
for r in range(6):
    y = top - hh - (r + 1) * rh
    s0 = days[0]["sessions"][r]
    c.setFillColor(SLATE); c.setFont("Helvetica-Bold", 12); c.drawString(gx + 4, y + rh / 2 + 1, s0["s"])
    c.setFont("Helvetica", 8); c.setFillColor(MUTED); c.drawString(gx + 4, y + rh / 2 - 10, s0["time"])
    for i, d in enumerate(days):
        n = d["sessions"][r]["count"]; col, t = heat(n)
        x = gx + lab_w + i * cw
        c.setFillColor(col); c.roundRect(x + 2, y + 2, cw - 4, rh - 4, 6, stroke=0, fill=1)
        c.setFillColor(white if t > 0.45 else HexColor("#422006")); c.setFont("Helvetica-Bold", 16)
        c.drawCentredString(x + cw / 2, y + rh / 2 - 5, str(n))
# legend
ly = top - hh - 6 * rh - 18
c.setFont("Helvetica", 8); c.setFillColor(MUTED); c.drawString(gx + lab_w, ly, f"Fewer ({lo})")
for k in range(40):
    col, _ = heat(lo + (hi - lo) * k / 39); c.setFillColor(col); c.rect(gx + lab_w + 52 + k * 4, ly - 2, 4, 9, stroke=0, fill=1)
c.setFillColor(MUTED); c.drawString(gx + lab_w + 52 + 40 * 4 + 6, ly, f"More ({hi})")

# right column
rx, rw = gx + lab_w + 5 * cw + 24, W - M - (gx + lab_w + 5 * cw + 24)
best = max(((s["count"], d["name"], s["s"]) for d in days for s in d["sessions"]))
worst = min(((s["count"], d["name"], s["s"]) for d in days for s in d["sessions"]))
def tile(y, label, big, sub, color):
    c.setFillColor(BG); c.setStrokeColor(LINE); c.roundRect(rx, y - 58, rw, 58, 8, stroke=1, fill=1)
    c.setFillColor(color); c.roundRect(rx, y - 58, 5, 58, 2, stroke=0, fill=1)
    c.setFillColor(MUTED); c.setFont("Helvetica", 8); c.drawString(rx + 14, y - 15, label.upper())
    c.setFillColor(color); c.setFont("Helvetica-Bold", 22); c.drawString(rx + 14, y - 40, big)
    c.setFillColor(SLATE); c.setFont("Helvetica", 9); c.drawRightString(rx + rw - 10, y - 40, sub)
ry = H - 108 - 24
tile(ry, "Most open slot", f"{best[0]} rooms", f"{best[1]} {best[2]}", HexColor("#15803D"))
tile(ry - 68, "Tightest slot", f"{worst[0]} rooms", f"{worst[1]} {worst[2]}", HexColor("#B45309"))
cnt = Counter()
for d in days:
    for s in d["sessions"]:
        for _, rooms in s["blocs"]:
            cnt.update(rooms)
topr = cnt.most_common(8)
ty = ry - 68 - 80
c.setFillColor(NAVY); c.setFont("Helvetica-Bold", 11); c.drawString(rx, ty, "Most often free")
c.setFont("Helvetica", 8); c.setFillColor(MUTED); c.drawString(rx, ty - 12, "number of sessions free, out of 30")
for k, (room, n) in enumerate(topr):
    y = ty - 30 - k * 19
    c.setFillColor(SLATE); c.setFont("Helvetica-Bold", 9.5); c.drawString(rx, y, room)
    bx, bw = rx + 78, rw - 78 - 28
    c.setFillColor(LINE); c.roundRect(bx, y - 1, bw, 9, 4, stroke=0, fill=1)
    c.setFillColor(TEAL); c.roundRect(bx, y - 1, max(8, bw * n / 30), 9, 4, stroke=0, fill=1)
    c.setFillColor(SLATE); c.setFont("Helvetica", 8.5); c.drawRightString(rx + rw, y, str(n))

# notes
c.setFillColor(MUTED); c.setFont("Helvetica", 7.8)
c.drawString(M, 42, "A room counts as free when no group has a class there in that session (regular timetable and makeup sessions for the exact date).")
c.drawString(M, 31, "Classes held on alternating weeks are counted as occupied every week, so a few rooms may be free that are not listed. Check the room before relying on it.")
footer(1); c.showPage()

# ---------- day pages ----------
GAP = 10
cw_card = (W - 2 * M - 2 * GAP) / 3
top_y = H - 54 - 14
card_h = (top_y - 34 - GAP) / 2
PAD, BADGE = 9, 14
LEAD = 1.2

def layout(s, size):
    rooms_w = cw_card - 2 * PAD - BADGE - 6
    rows = []
    for bloc, rooms in s["blocs"]:
        p, ph = para(", ".join(rooms), size, w=rooms_w, lead=size * LEAD)
        rows.append((bloc, p, ph, max(BADGE, ph) + 3))
    return rows, sum(r[3] for r in rows)

AVAIL = card_h - 28 - 12
FONT = 8.4
while FONT > 6.5 and max(layout(s_, FONT)[1] for d_ in days for s_ in d_["sessions"]) > AVAIL:
    FONT -= 0.1
print("font", round(FONT, 1))

def draw_card(x, y_top, s):
    c.setFillColor(white); c.setStrokeColor(LINE); c.setLineWidth(0.8)
    c.roundRect(x, y_top - card_h, cw_card, card_h, 9, stroke=1, fill=1)
    c.setFillColor(BG); c.roundRect(x + 0.5, y_top - 28, cw_card - 1, 27.5, 8, stroke=0, fill=1)
    c.setFillColor(LINE); c.rect(x + 0.5, y_top - 28, cw_card - 1, 0.8, stroke=0, fill=1)
    c.setFillColor(NAVY); c.setFont("Helvetica-Bold", 14); c.drawString(x + PAD, y_top - 20, s["s"])
    c.setFillColor(MUTED); c.setFont("Helvetica", 9); c.drawString(x + PAD + 30, y_top - 19.5, s["time"])
    col = count_col(s["count"]); label = f"{s['count']} free"
    c.setFont("Helvetica-Bold", 9.5); tw = c.stringWidth(label, "Helvetica-Bold", 9.5)
    c.setFillColor(col); c.roundRect(x + cw_card - PAD - tw - 14, y_top - 23, tw + 14, 16, 8, stroke=0, fill=1)
    c.setFillColor(white); c.drawString(x + cw_card - PAD - tw - 7, y_top - 18.5, label)
    rows, tot = layout(s, FONT)
    assert tot <= AVAIL + 2, ("overflow", s["s"], tot, AVAIL)
    y = y_top - 28 - 8
    for bloc, p, ph, rh_ in rows:
        c.setFillColor(HexColor(BLOC_COL.get(bloc, "#475569")))
        c.roundRect(x + PAD, y - BADGE, BADGE, BADGE, 4, stroke=0, fill=1)
        c.setFillColor(white); c.setFont("Helvetica-Bold", 9); c.drawCentredString(x + PAD + BADGE / 2, y - BADGE + 4.2, bloc)
        p.wrap(cw_card - 2 * PAD - BADGE - 6, 1000)
        text_top = y - (BADGE - ph) / 2 if ph <= BADGE else y
        p.drawOn(c, x + PAD + BADGE + 6, text_top - ph)
        y -= rh_

for idx, d in enumerate(days):
    c.setFillColor(NAVY); c.rect(0, H - 54, W, 54, stroke=0, fill=1)
    c.setFillColor(TEAL); c.rect(0, H - 54, W, 3, stroke=0, fill=1)
    c.setFillColor(white); c.setFont("Helvetica-Bold", 24); c.drawString(M, H - 36, d["name"])
    nw = c.stringWidth(d["name"], "Helvetica-Bold", 24)
    c.setFont("Helvetica", 12); c.setFillColor(HexColor("#99F6E4")); c.drawString(M + nw + 12, H - 35, f"{d['day']} {d['date']:%B %Y}")
    b = max(d["sessions"], key=lambda s: s["count"])
    c.setFont("Helvetica", 9.5); c.setFillColor(HexColor("#CBD5E1"))
    c.drawRightString(W - M, H - 35, f"Most open: {b['s']}  ({b['count']} rooms)")
    for k, s in enumerate(d["sessions"]):
        col, row = k % 3, k // 3
        draw_card(M + col * (cw_card + GAP), top_y - row * (card_h + GAP), s)
    footer(idx + 2); c.showPage()
c.save()
print("ok", card_h, cw_card)
