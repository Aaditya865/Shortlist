# Shortlist | Internship and Job Application Tracker

[**Open Shortlist**](https://shortlist-aaditya865.onrender.com/) · [View statistics](https://shortlist-aaditya865.onrender.com/stats)

A single-user Flask application for manually tracking internships and jobs. The homepage puts upcoming deadlines first. The stats page shows how many applications received a response and which sources led to offers.

![Shortlist stats with 15 fictional applications](screenshots/stats.png)

## Setup

Use Python 3.11 or newer. Tested on Python 3.12. Run the commands in the folder containing app.py.

### Windows PowerShell

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_hex(32))"
~~~

If your Windows Python launcher uses `py`, use `py -3.12 -m venv .venv` for the first command. Keep an existing .env if you already have one.

### macOS or Linux

~~~sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
python -c "import secrets; print(secrets.token_hex(32))"
~~~

### Configure and start

Paste the generated string after `SECRET_KEY=` in `.env`. This key signs browser sessions. Without a configured key the app generates a temporary one on startup. Never commit your key or database.

`DATABASE_PATH=tracker.db` saves the SQLite file beside db.py. You can also supply an absolute path. For an empty personal tracker after trying the demo, change the path to `personal.db` and restart. The existing sample database remains intact.

On Windows, run the following commands. On macOS or Linux, replace `.\.venv\Scripts\python.exe` with `python` in the activated environment.

~~~powershell
# Optional sample data
.\.venv\Scripts\python.exe seed.py

# Start the local server
.\.venv\Scripts\python.exe app.py
~~~

Open [Applications](http://127.0.0.1:5000/) or [Stats](http://127.0.0.1:5000/stats). Press Ctrl+C in the terminal to stop the server. The app creates its table and indexes automatically. The optional seed command inserts 15 fictional ECE-related examples only when the table is empty.

## Using the tracker

- **Add application** saves the company, role, source, application date, deadline, status and notes. Only the company is required. The application date defaults to today and can be cleared. A deadline earlier than the application date is rejected.
- **Applications** lists upcoming deadlines first, then overdue applications, then undated entries. Today through three days from today are marked red. Overdue dates are marked in amber. These are on-page reminders.
- **Search** matches part of the company or role. Combine it with a status and choose Filter.
- **Status** changes save immediately using a small JavaScript request. Without JavaScript, press Save instead. OA means online assessment. Select the company or Edit to change other fields. Delete opens a confirmation page.
- **Export CSV** downloads the current filtered results, including notes. Clear the filters to export all applications.
- **Stats** uses the whole database, independent of the homepage filters. Updates replace the current status. There is no history of earlier stages.

## REST status updates

When you change a dropdown, [tracker.js](static/tracker.js) sends a PATCH request to `/api/applications/<id>` with a JSON body such as `{"status":"Interview"}`. It sends the form token in the `X-CSRF-Token` header. Flask validates the request and uses the same SQLite function as the standard form. An invalid status returns 400 and a missing application returns 404.

The CSV endpoint `GET /export.csv` accepts the same `q` and `status` filters as the homepage. Values beginning with spreadsheet formula characters are prefixed with an apostrophe for safer export.

## Understanding the SQL

The three named queries in [queries.sql](queries.sql) are the exact statements executed by [db.py](db.py). All totals, grouped counts and percentages are calculated in SQLite.

The response rate is the percentage of applications currently at OA, Interview, Offer or Rejected. A rejection counts as a response. The sample data has 8 replies from 15 applications, or 53.3%. An empty tracker shows 0%. Interview and offer counts represent current stages only.

The stats page uses one Chart.js 4.4.9 bar chart loaded from jsDelivr. The chart needs internet access. The numeric counts and source table remain available offline. No application records are sent to a separate stats service.

## Project guide

| File | Purpose |
| --- | --- |
| app.py | Flask routes, session protection and page rendering |
| db.py | Built-in sqlite3 connections, validation, CRUD, filters and query execution |
| schema.sql | Table, constraints and status and deadline indexes |
| queries.sql | Documented SQL for overall results, stages and sources |
| seed.py | Repeat-safe sample data using dates relative to today |
| templates/ | Jinja2 pages. Edit reuses the add form |
| static/style.css | Responsive table, form and chart layouts |
| static/tracker.js | Dropdown autosave and feedback |
| tests/test_db.py, tests/test_web.py | Database and HTTP tests using temporary SQLite files |

## Tests

~~~powershell
.\.venv\Scripts\python.exe -m pytest -q
~~~

On macOS or Linux use `python -m pytest -q`. The tests do not touch your application data. They cover creation, updates, deletion, validation, searching, filters, date boundaries, indexes, statistics and seeding.

## Public demo

The free Render blueprint in [render.yaml](render.yaml) runs one synchronous Gunicorn worker with PUBLIC_DEMO=1 and a generated secret key. Each browser session receives its own SQLite database with 15 fictional examples. The server clears inactive workspaces after two hours on subsequent visits, and keeps at most 200 workspaces. Restarts clear the demo. Use fictional data only.

For personal tracking run locally with PUBLIC_DEMO=0. Keep the Flask development server on localhost. There is no user login, email integration or automatic job-board import.

Maintained by [Aditya Pawar](https://github.com/Aaditya865).
