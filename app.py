"""Incident Response Tracker — End-to-end incident management for TPMs."""

from flask import Flask, render_template, request, redirect, url_for, flash
from models import get_db, init_db, seed_data
from datetime import datetime

app = Flask(__name__)
app.secret_key = "incident-tracker-dev-key"


@app.before_request
def before_first():
    init_db()
    seed_data()


@app.route("/")
def dashboard():
    conn = get_db()
    incidents = conn.execute(
        "SELECT * FROM incidents ORDER BY created_at DESC"
    ).fetchall()

    total = len(incidents)
    open_count = sum(1 for i in incidents if i["status"] in ("Open", "Triaged", "Mitigating"))
    resolved_count = sum(1 for i in incidents if i["status"] in ("Resolved", "Postmortem Complete"))

    # Calculate MTTR for resolved incidents
    mttr_values = []
    for inc in incidents:
        if inc["resolved_at"] and inc["created_at"]:
            created = datetime.strptime(inc["created_at"], "%Y-%m-%d %H:%M:%S")
            resolved = datetime.strptime(inc["resolved_at"], "%Y-%m-%d %H:%M:%S")
            mttr_values.append((resolved - created).total_seconds() / 3600)
    avg_mttr = round(sum(mttr_values) / len(mttr_values), 1) if mttr_values else 0

    # Severity breakdown
    sev_counts = {}
    for inc in incidents:
        sev = inc["severity"]
        sev_counts[sev] = sev_counts.get(sev, 0) + 1

    # Monthly incident counts for chart
    monthly = {}
    for inc in incidents:
        month = inc["created_at"][:7]
        monthly[month] = monthly.get(month, 0) + 1

    conn.close()
    return render_template(
        "dashboard.html",
        incidents=incidents,
        total=total,
        open_count=open_count,
        resolved_count=resolved_count,
        avg_mttr=avg_mttr,
        sev_counts=sev_counts,
        monthly=dict(sorted(monthly.items())),
    )


@app.route("/incident/<int:incident_id>")
def incident_detail(incident_id):
    conn = get_db()
    incident = conn.execute(
        "SELECT * FROM incidents WHERE id = ?", (incident_id,)
    ).fetchone()
    timeline = conn.execute(
        "SELECT * FROM timeline_events WHERE incident_id = ? ORDER BY event_time",
        (incident_id,),
    ).fetchall()
    actions = conn.execute(
        "SELECT * FROM action_items WHERE incident_id = ? ORDER BY priority",
        (incident_id,),
    ).fetchall()
    conn.close()
    return render_template(
        "incident_detail.html",
        incident=incident,
        timeline=timeline,
        actions=actions,
    )


@app.route("/incident/new", methods=["GET", "POST"])
def new_incident():
    if request.method == "POST":
        conn = get_db()
        conn.execute(
            """INSERT INTO incidents (title, description, severity, owner,
               affected_services, customer_impact, detection_method)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (
                request.form["title"],
                request.form["description"],
                request.form["severity"],
                request.form["owner"],
                request.form["affected_services"],
                request.form["customer_impact"],
                request.form["detection_method"],
            ),
        )
        conn.commit()
        incident_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
        conn.execute(
            "INSERT INTO timeline_events (incident_id, event_type, description, author) VALUES (?, ?, ?, ?)",
            (incident_id, "Detection", f"Incident created: {request.form['title']}", request.form["owner"]),
        )
        conn.commit()
        conn.close()
        flash("Incident created successfully", "success")
        return redirect(url_for("incident_detail", incident_id=incident_id))
    return render_template("new_incident.html")


@app.route("/incident/<int:incident_id>/update-status", methods=["POST"])
def update_status(incident_id):
    new_status = request.form["status"]
    conn = get_db()
    if new_status in ("Resolved", "Postmortem Complete"):
        conn.execute(
            "UPDATE incidents SET status = ?, resolved_at = CURRENT_TIMESTAMP WHERE id = ?",
            (new_status, incident_id),
        )
    else:
        conn.execute(
            "UPDATE incidents SET status = ? WHERE id = ?", (new_status, incident_id)
        )
    conn.execute(
        "INSERT INTO timeline_events (incident_id, event_type, description, author) VALUES (?, ?, ?, ?)",
        (incident_id, "Status Change", f"Status changed to {new_status}", "System"),
    )
    conn.commit()
    conn.close()
    flash(f"Status updated to {new_status}", "success")
    return redirect(url_for("incident_detail", incident_id=incident_id))


@app.route("/incident/<int:incident_id>/add-timeline", methods=["POST"])
def add_timeline(incident_id):
    conn = get_db()
    conn.execute(
        "INSERT INTO timeline_events (incident_id, event_type, description, author) VALUES (?, ?, ?, ?)",
        (incident_id, request.form["event_type"], request.form["description"], request.form["author"]),
    )
    conn.commit()
    conn.close()
    flash("Timeline event added", "success")
    return redirect(url_for("incident_detail", incident_id=incident_id))


@app.route("/incident/<int:incident_id>/add-action", methods=["POST"])
def add_action(incident_id):
    conn = get_db()
    conn.execute(
        "INSERT INTO action_items (incident_id, title, assignee, priority, due_date) VALUES (?, ?, ?, ?, ?)",
        (incident_id, request.form["title"], request.form["assignee"], request.form["priority"], request.form["due_date"]),
    )
    conn.commit()
    conn.close()
    flash("Action item added", "success")
    return redirect(url_for("incident_detail", incident_id=incident_id))


@app.route("/analytics")
def analytics():
    conn = get_db()
    incidents = conn.execute("SELECT * FROM incidents ORDER BY created_at").fetchall()

    # MTTR by severity
    mttr_by_sev = {}
    for inc in incidents:
        if inc["resolved_at"] and inc["created_at"]:
            created = datetime.strptime(inc["created_at"], "%Y-%m-%d %H:%M:%S")
            resolved = datetime.strptime(inc["resolved_at"], "%Y-%m-%d %H:%M:%S")
            hours = (resolved - created).total_seconds() / 3600
            sev = inc["severity"]
            mttr_by_sev.setdefault(sev, []).append(hours)

    avg_mttr_by_sev = {k: round(sum(v) / len(v), 1) for k, v in mttr_by_sev.items()}

    # Detection method breakdown
    detection = {}
    for inc in incidents:
        method = inc["detection_method"] or "Unknown"
        detection[method] = detection.get(method, 0) + 1

    # Action item stats
    actions = conn.execute("SELECT * FROM action_items").fetchall()
    action_total = len(actions)
    action_done = sum(1 for a in actions if a["status"] == "Done")
    action_open = sum(1 for a in actions if a["status"] == "Open")

    conn.close()
    return render_template(
        "analytics.html",
        avg_mttr_by_sev=avg_mttr_by_sev,
        detection=detection,
        action_total=action_total,
        action_done=action_done,
        action_open=action_open,
    )


if __name__ == "__main__":
    app.run(debug=True, port=5000)
