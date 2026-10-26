# Weekly free classrooms export

Produces, for one week (Monday to Friday), the list of **free classrooms for every
session (S1 to S6)**, as a PDF, a Markdown file and a JSON file.
Use it when you need the whole week at once (events, club meetings, revision rooms)
without keeping the app running every day.

```
tools/weekly-export/
  export_week.py     # main script: refresh data -> compute the week -> write files
  make_pdf.py        # builds the PDF from the JSON (called by export_week.py --pdf)
  requirements.txt   # reportlab (only needed for the PDF)
  output/            # generated files (git-ignored)
```

## How it works

1. The Django server (this repo's `server/`) scrapes every group's timetable and makeup
   sessions (rattrapage) from the ISSATSO backoffice into PostgreSQL.
2. `export_week.py` reads those groups through the local API, then, for each day of the
   chosen week, marks a room as occupied if any group has a class there in that session
   (regular timetable, plus makeup sessions on that exact date). Free rooms = all rooms
   minus occupied ones.
3. It writes `free_classrooms_<monday>.json`, `.md` and `.pdf` to `output/`.

The scraper only sees what the ISSATSO backoffice returns, so the numbers are only as
fresh as the last update. Always run with `--update` right before exporting.

## Requirements

- Docker Desktop
- Python 3.8+ (the script itself uses only the standard library)
- `pip install -r requirements.txt` (only for the PDF)
- A valid ISSATSO backoffice token, put in `server/.env` as `TOKEN=...`
  (without the `Bearer ` prefix). **Never commit this file.** Tokens expire, so if the
  update fails with 401/403, get a fresh one and replace it.

## Every year / every week: the steps

1. Clone the repo and create `server/.env` (copy `server/.env.sample`):

   ```env
   DEBUG=true
   SECRET_KEY=any-long-random-string
   TOKEN=<fresh ISSATSO token>
   ISSATSO_API_URL=https://issatso.rnu.tn/bo/public/api/
   PG_DATABASE=postgres
   PG_USERNAME=postgres
   PG_PASSWORD=password
   PG_HOST=db
   PG_PORT=5432
   ```

   Values must have no quotes and no trailing comments. The URL must end with `/`.

2. Start the server and the database (the client is not needed):

   ```bash
   docker compose up --build server db
   ```

   Wait for the line saying the Django development server is running on port 8000.

3. In a second terminal, from the repo root:

   ```bash
   pip install -r tools/weekly-export/requirements.txt
   python tools/weekly-export/export_week.py --update --pdf
   ```

   - `--update` refreshes all timetables first (a few minutes, about 100 groups).
   - On Saturday/Sunday it exports the coming week; otherwise the current week.
   - To pick a week explicitly: `--monday 2026-10-26`.

4. Take the files from `tools/weekly-export/output/`:
   `free_classrooms_<monday>.pdf` is the one to share.

5. Stop everything: `docker compose down`.

If the data is already fresh, you can skip `--update`.

## Options

| Option | Meaning |
| --- | --- |
| `--update` | Refresh the DB from ISSATSO first. Reads `TOKEN` from the environment or `server/.env`. |
| `--pdf` | Also build the PDF. |
| `--monday YYYY-MM-DD` | Export a specific week (must be a Monday). |
| `--out DIR` | Output folder (default `tools/weekly-export/output`). |
| `--api URL` | API base URL (default `http://localhost:8000/api/`). |

On Windows PowerShell, use `python` as shown; if you call the update with curl yourself,
use `curl.exe`.

## Troubleshooting

| Symptom | Cause / fix |
| --- | --- |
| `password authentication failed for user "postgres"` | `PG_*` values in `server/.env` do not match `docker-compose.yml` (password is `password`, host is `db`). Remove quotes and inline comments. |
| `No groups in the database` | The update never ran or failed. Run with `--update` and read the error. |
| 401/403 on update | Token expired or wrong. Replace `TOKEN` in `server/.env`, restart the server container. |
| Warning: groups have no timetable rows | Partial scrape (token or network issue). Re-run with `--update` before trusting the output. |
| Almost every room shows as free | Same cause as the line above: the DB is empty or stale. |
| `PDF build failed` | `pip install -r tools/weekly-export/requirements.txt`. |

## Limits to know

- "Free" means no group has a class in that room in that session. It does not know
  about locked rooms, maintenance or reservations made outside the timetable.
- The timetable column "Regime" (alternating weeks) is ignored, as in the original app:
  a room used only every other week is treated as occupied every week. Lists can miss
  some free rooms but should not show a busy room as free.
- Makeup sessions added or moved after the last update are not included. Re-run with
  `--update` the day you need the data.
- The room list comes from the app's hardcoded `CLASSROOMS`. If rooms change, update it in
  `server/api/helpers.py`.
- Sessions S1 to S6 are Monday to Friday. Saturday (S4' etc.) is not exported.
