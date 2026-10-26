#!/usr/bin/env python3
"""
Export free classrooms for every session, Monday -> Friday of one week.

Needs: the local server running (docker compose up ... server db) and the DB
already filled (call /api/groups/update first). Uses only the Python stdlib.

Usage:
    python export_week.py --update --pdf       # the usual one-command run
    python export_week.py                      # export only (DB already fresh)
    python export_week.py --monday 2026-10-26  # a specific week
    python export_week.py --api http://localhost:8000/api/

Outputs go to ./output/ : free_classrooms_<monday>.json / .md / .pdf
"""
import argparse
import datetime as dt
import json
import os
import subprocess
import sys
from collections import defaultdict
from pathlib import Path
from urllib.request import Request, urlopen

DAYS = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi"]
DAY_PREFIX = {f"{i + 1}-{d}": d for i, d in enumerate(DAYS + ["Samedi"])}
SESSIONS = ["S1", "S2", "S3", "S4", "S5", "S6"]
TIMES = {
    "S1": "08:30-10:00", "S2": "10:10-11:40", "S3": "11:50-13:20",
    "S4": "13:50-15:20", "S5": "15:30-17:00", "S6": "17:10-18:40",
}


def get_json(url):
    with urlopen(url, timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))


def load_token():
    """TOKEN from the environment, else from server/.env found above this script."""
    tok = os.environ.get("TOKEN")
    if not tok:
        here = Path(__file__).resolve()
        for base in here.parents:
            env = base / "server" / ".env"
            if env.exists():
                for line in env.read_text(encoding="utf-8").splitlines():
                    if line.startswith("TOKEN="):
                        tok = line.split("=", 1)[1].split("#")[0].strip().strip("\"'")
                        break
                break
    if tok and tok.lower().startswith("bearer "):
        tok = tok[7:]
    return tok


def run_update(api, token):
    print("Updating timetables from ISSATSO (takes a few minutes)...")
    req = Request(api + "groups/update", headers={"Authorization": f"Bearer {token}"})
    with urlopen(req, timeout=1800) as r:
        print("Update response:", r.read().decode("utf-8")[:200])


def fetch_all_groups(api):
    groups, url = [], api + "groups/"
    while url:
        page = get_json(url)
        groups.extend(page["results"])
        url = page.get("next")
    return groups


def pick_monday(arg):
    if arg:
        return dt.date.fromisoformat(arg)
    today = dt.datetime.now(dt.timezone(dt.timedelta(hours=1))).date()
    # Saturday/Sunday -> the coming week
    return today + dt.timedelta(days=(7 - today.weekday()) if today.weekday() >= 5 else -today.weekday())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--api", default="http://localhost:8000/api/")
    ap.add_argument("--monday", help="YYYY-MM-DD of the Monday to export")
    ap.add_argument("--update", action="store_true",
                    help="refresh the DB from ISSATSO first (needs TOKEN in env or server/.env)")
    ap.add_argument("--pdf", action="store_true", help="also build the PDF (needs reportlab)")
    ap.add_argument("--out", default=str(Path(__file__).parent / "output"), help="output folder")
    args = ap.parse_args()
    api = args.api if args.api.endswith("/") else args.api + "/"

    monday = pick_monday(args.monday)
    dates = {d: monday + dt.timedelta(days=i) for i, d in enumerate(DAYS)}
    date_to_day = {v.strftime("%d/%m/%Y"): k for k, v in dates.items()}

    if args.update:
        token = load_token()
        if not token:
            raise SystemExit("No TOKEN found. Set TOKEN in server/.env or as an environment variable.")
        run_update(api, token)

    all_rooms = {c["label"] for c in get_json(api + "classrooms/")["classrooms"]}
    groups = fetch_all_groups(api)
    if not groups:
        raise SystemExit("No groups in the database. Run /api/groups/update first.")

    weekly = defaultdict(set)    # (day, session) -> rooms, from the regular timetables
    makeup = defaultdict(set)    # (day, session) -> rooms, from rattrapage on that exact date
    empty_tt = []

    for g in groups:
        tt = g.get("timetable_info_json") or {}
        day, rows_used = None, 0
        for i in range(1, int(tt.get("num_rows", 0)) + 1):
            row = tt.get(f"row_{i}") or []
            if not row:
                continue
            first = row[0].strip()
            if first in DAY_PREFIX:
                day = DAY_PREFIX[first]
            elif first in SESSIONS and day and len(row) > 6:
                room = row[6].strip()
                if room:
                    weekly[(day, first)].add(room)
                    rows_used += 1
        if rows_used == 0:
            empty_tt.append(g["name"])

        rem = g.get("remedial_info_json") or {}
        for i in range(1, int(rem.get("num_rows", 0)) + 1):
            row = rem.get(f"row_{i}") or []
            if len(row) < 6:
                continue  # e.g. "Aucune séance de rattrapage"
            day_name = date_to_day.get(row[1].strip())
            session, room = row[2].strip(), row[5].strip()
            if day_name and session in SESSIONS and room:
                makeup[(day_name, session)].add(room)

    result = {
        "generated_at": dt.datetime.now().isoformat(timespec="seconds"),
        "week": {"monday": monday.isoformat(), "friday": dates["Vendredi"].isoformat()},
        "groups_used": len(groups),
        "days": {},
    }
    for day in DAYS:
        result["days"][day] = {"date": dates[day].isoformat()}
        for s in SESSIONS:
            occupied = weekly[(day, s)] | makeup[(day, s)]
            free = sorted(all_rooms - occupied)
            result["days"][day][s] = {
                "time": TIMES[s],
                "free_count": len(free),
                "free": free,
                "makeup_rooms": sorted(makeup[(day, s)]),
            }

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    stem = f"free_classrooms_{monday.isoformat()}"
    (out / f"{stem}.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

    md = [f"# Free classrooms, {monday:%d/%m/%Y} to {dates['Vendredi']:%d/%m/%Y}\n"]
    for day in DAYS:
        md.append(f"\n## {day} {dates[day]:%d/%m}\n")
        for s in SESSIONS:
            e = result["days"][day][s]
            md.append(f"\n**{s} ({e['time']})**: {e['free_count']} free\n")
            by_bloc = defaultdict(list)
            for r in e["free"]:
                by_bloc[r[0]].append(r)
            for bloc in sorted(by_bloc):
                md.append(f"- {bloc}: {', '.join(by_bloc[bloc])}")
    (out / f"{stem}.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    print(f"Week {monday} -> {dates['Vendredi']} | groups: {len(groups)} | rooms: {len(all_rooms)}")
    if empty_tt:
        print(f"WARNING: {len(empty_tt)} groups have no timetable rows (token/update problem?): "
              f"{', '.join(empty_tt[:8])}{'...' if len(empty_tt) > 8 else ''}")
    print(f"Wrote {out / (stem + '.json')} and {out / (stem + '.md')}")

    if args.pdf:
        pdf = out / f"{stem}.pdf"
        r = subprocess.run([sys.executable, str(Path(__file__).parent / "make_pdf.py"),
                            str(out / f"{stem}.json"), str(pdf)])
        if r.returncode != 0:
            raise SystemExit("PDF build failed. Is reportlab installed? pip install -r requirements.txt")
        print(f"Wrote {pdf}")


if __name__ == "__main__":
    main()
