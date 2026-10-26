# ISSATSo Schedule Scrapper

This repository contains an [API](./server) that fetches the schedule of the students of the Higher Institute of Applied Sciences and Technology of Sousse (ISSATSo) from the official website and based on that it provides information about Available classrooms in a specific day and session or the availability of a single classroom in a week, all returned in JSON format and it is consumed by an interactive and responsive [frontend](./client) application.

## Features

- Fetch the schedule of the students of the Higher Institute of Applied Sciences and Technology of Sousse (ISSATSo) from the official website.
- Provide information about Available classrooms in a specific day and session.
- Provide information about the availability of a single classroom in a week.
- Export the free classrooms of a whole week (Monday to Friday, sessions S1 to S6) as a PDF, Markdown and JSON, see [Weekly export](#weekly-free-classrooms-export).

## Technologies

- [ReactJS](https://reactjs.org/)
- [Django](https://www.djangoproject.com/)
- [Django Rest Framework](https://www.django-rest-framework.org/)
- [BeautifulSoup](https://www.crummy.com/software/BeautifulSoup/bs4/doc/)
- [Requests](https://requests.readthedocs.io/en/master/)
- [Docker](https://www.docker.com/)
- [Azure Functions](https://azure.microsoft.com/en-us/services/functions/)

## Weekly free classrooms export

The [`tools/weekly-export`](./tools/weekly-export) script produces the free classrooms of every session (S1 to S6) for one week, Monday to Friday, as a ready-to-share PDF, plus Markdown and JSON files. Use it when you need the whole week at once, without running the app every day.

### Quick start

1. Create `server/.env` from `server/.env.sample` and set `TOKEN` to a valid ISSATSO backoffice token (without the `Bearer ` prefix). Never commit this file.
2. Start the API and the database:

   ```bash
   docker compose up --build server db
   ```

3. In another terminal, from the repository root:

   ```bash
   pip install -r tools/weekly-export/requirements.txt
   python tools/weekly-export/export_week.py --update --pdf
   ```

4. Get the files from `tools/weekly-export/output/` (`free_classrooms_<monday>.pdf` is the one to share), then run `docker compose down`.

`--update` refreshes all timetables first (a few minutes). On Saturday and Sunday the script exports the coming week; use `--monday YYYY-MM-DD` to choose another week.

Full options, troubleshooting and the limits of the data are in [`tools/weekly-export/README.md`](./tools/weekly-export/README.md).

