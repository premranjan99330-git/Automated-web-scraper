import csv
import io
import json
import os
from datetime import datetime
from flask import Flask, jsonify, render_template, request, Response
from database.db import get_all_sites, get_jobs, get_records, get_record_count, init_db
from scraper.config import EXPORT_DIR

app = Flask(__name__)
os.makedirs(EXPORT_DIR, exist_ok=True)


@app.route("/")
def index():
    sites = get_all_sites()
    jobs = get_jobs(limit=20)
    return render_template("index.html", sites=sites, jobs=jobs)


@app.route("/api/sites")
def api_sites():
    return jsonify(get_all_sites())


@app.route("/api/jobs")
def api_jobs():
    site_id = request.args.get("site_id")
    limit = int(request.args.get("limit", 50))
    return jsonify(get_jobs(site_id=site_id, limit=limit))


@app.route("/api/records/<site_id>")
def api_records(site_id):
    limit = int(request.args.get("limit", 100))
    offset = int(request.args.get("offset", 0))
    records = get_records(site_id, limit=limit, offset=offset)
    total = get_record_count(site_id)
    return jsonify({"total": total, "records": records})


@app.route("/api/trigger/<site_id>", methods=["POST"])
def api_trigger(site_id):
    try:
        from scheduler.tasks import run_scrape_job
        task = run_scrape_job.delay(site_id)
        return jsonify({"status": "queued", "task_id": task.id})
    except Exception as e:
        return jsonify({"status": "error", "error": str(e)}), 500


@app.route("/api/export/<site_id>")
def api_export(site_id):
    fmt = request.args.get("format", "csv")
    records = get_records(site_id, limit=10000)

    if not records:
        return jsonify({"error": "No records found"}), 404

    if fmt == "json":
        filename = f"{site_id}_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.json"
        filepath = os.path.join(EXPORT_DIR, filename)
        with open(filepath, "w") as f:
            json.dump(records, f, indent=2, default=str)
        return Response(
            json.dumps(records, default=str),
            mimetype="application/json",
            headers={"Content-Disposition": f"attachment; filename={filename}"},
        )

    # CSV export
    filename = f"{site_id}_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.csv"
    filepath = os.path.join(EXPORT_DIR, filename)
    keys = [k for k in records[0].keys()]
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=keys, extrasaction="ignore")
    writer.writeheader()
    writer.writerows(records)
    csv_content = output.getvalue()

    with open(filepath, "w") as f:
        f.write(csv_content)

    return Response(
        csv_content,
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


if __name__ == "__main__":
    init_db()
    app.run(debug=True, host="0.0.0.0", port=5000)
