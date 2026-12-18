"""Web routes for Shortlist. Run with python app.py."""
import csv
import io
import os
import secrets
from datetime import date

from flask import Flask, Response, abort, flash, redirect, render_template, request, session, url_for

import db

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY") or secrets.token_hex(32)
app.config["PUBLIC_DEMO"] = os.getenv("PUBLIC_DEMO") == "1"
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
if app.config["PUBLIC_DEMO"]:
    app.config["MAX_CONTENT_LENGTH"] = 32 * 1024
    app.config["SESSION_COOKIE_SECURE"] = True
else:
    db.init_db()


@app.get("/health")
def health():
    return {"status": "ok", "demo": app.config["PUBLIC_DEMO"]}


@app.after_request
def prevent_shared_caching(response):
    if request.endpoint != "static":
        response.headers["Cache-Control"] = "private, no-store"
    return response


@app.before_request
def protect_forms():
    if request.endpoint in (None, "static", "health"):
        return
    if request.method in ("POST", "PATCH"):
        token = session.get("csrf_token")
        supplied = request.headers.get("X-CSRF-Token") or request.form.get("csrf_token")
        if not token or supplied != token:
            if request.method == "PATCH":
                return {"error": "Reload the page to renew your session."}, 400
            abort(400, "Please reload the page and submit the form again.")
    elif "csrf_token" not in session:
        session["csrf_token"] = secrets.token_urlsafe(32)


    if app.config["PUBLIC_DEMO"]:
        from demo import open_workspace
        open_workspace()


@app.get("/")
def index():
    search = request.args.get("q", "").strip()
    status = request.args.get("status", "")
    return render_template("index.html", rows=db.list_applications(search, status),
                           search=search, status=status, statuses=db.STATUSES)


@app.route("/add", methods=["GET", "POST"])
def add():
    values = {"applied_on": date.today().isoformat(), "status": "Applied"}
    if request.method == "POST":
        values = request.form
        try:
            db.add_application(values)
        except ValueError as error:
            flash(str(error), "error")
        else:
            flash("Application added.")
            return redirect(url_for("index"))
    return render_template("add.html", item=values, sources=db.SOURCES, statuses=db.STATUSES)


@app.route("/edit/<int:app_id>", methods=["GET", "POST"])
def edit(app_id):
    values = db.get_application(app_id)
    if values is None:
        abort(404)
    if request.method == "POST":
        values = request.form
        try:
            if not db.update_application(app_id, values):
                abort(404)
        except ValueError as error:
            flash(str(error), "error")
        else:
            flash("Application updated.")
            return redirect(url_for("index"))
    return render_template("edit.html", item=values, sources=db.SOURCES, statuses=db.STATUSES)


@app.patch("/api/applications/<int:app_id>")
def patch_application(app_id):
    """Only the status can be changed through this endpoint."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or set(data) != {"status"}:
        return {"error": "Send a JSON object containing only status."}, 400
    try:
        if not db.update_status(app_id, data["status"]):
            return {"error": "Application no longer exists."}, 404
    except ValueError as error:
        return {"error": str(error)}, 400
    return {"id": app_id, "status": data["status"]}


@app.get("/export.csv")
def export_csv():
    rows = db.list_applications(request.args.get("q", ""), request.args.get("status", ""))
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    columns = ("company", "role", "source", "applied_on", "deadline", "status", "notes")
    writer.writerow(columns)
    for row in rows:
        cells = []
        for column in columns:
            value = row[column] or ""
            # Stop spreadsheet apps from interpreting user text as formulas.
            if value.lstrip().startswith(("=", "+", "-", "@")):
                value = "'" + value
            cells.append(value)
        writer.writerow(cells)
    return Response("\ufeff" + output.getvalue(), mimetype="text/csv", headers={
        "Content-Disposition": f"attachment; filename=shortlist-{date.today()}.csv",
        "Cache-Control": "no-store",
    })


@app.post("/status/<int:app_id>")
def change_status(app_id):
    try:
        if not db.update_status(app_id, request.form.get("status")):
            abort(404)
        flash("Status updated.")
    except ValueError as error:
        flash(str(error), "error")
    return redirect(url_for("index", q=request.args.get("q", ""), status=request.args.get("status", "")))


@app.route("/delete/<int:app_id>", methods=["GET", "POST"])
def delete(app_id):
    item = db.get_application(app_id)
    if item is None:
        abort(404)
    if request.method == "POST":
        db.delete_application(app_id)
        flash("Application deleted.")
        return redirect(url_for("index"))
    return render_template("delete.html", item=item)


@app.get("/stats")
def stats():
    return render_template("stats.html", **db.get_stats())


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
