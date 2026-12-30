from flask_wtf.csrf import CSRFProtect
from db import connect, setting
from flask import Flask, render_template, request, redirect, url_for, session, flash, abort
from uuid import uuid4
from datetime import date, datetime
import pymysql
from werkzeug.security import check_password_hash

from functools import wraps
app = Flask(__name__)
app.secret_key = setting("SECRET_KEY")
CSRFProtect(app)
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

def get_db():
    return connect(cursorclass=pymysql.cursors.DictCursor)
@app.route("/")
def home():
    if "user_id" not in session:
        return redirect(url_for("login"))
    n = "SELECT COUNT(*) AS n FROM "
    cards = [  # label, table/filter, link, icon, colour, doctor only
        ("Patients", "patients", url_for("patients"), "people", "blue", False),
        ("Today's visits", "appointments WHERE DATE(appointment_time) = CURDATE()",
         url_for("records", kind="today"), "calendar-check", "green", False),
        ("Upcoming appointments", "appointments WHERE appointment_time >= NOW()",
         url_for("appointments"), "clock", "teal", False),
        ("Clinicians", "providers", url_for("records", kind="clinicians"), "person-badge", "blue", False),
        ("All visits", "encounters", url_for("records", kind="visits"), "hospital", "green", True),
        ("Conditions", "conditions", url_for("records", kind="conditions"), "heart-pulse", "teal", True),
        ("Medications", "medications", url_for("records", kind="medications"), "capsule", "blue", True),
        ("Allergies", "allergies", url_for("records", kind="allergies"), "shield-exclamation", "green", True),
    ]
    stats = []
    with get_db() as db, db.cursor() as cur:
        for label, source, link, icon, colour, private in cards:
            if private and session["role"] != "doctor":
                continue
            cur.execute(n + source)
            stats.append((label, cur.fetchone()["n"], link, icon, colour))
    return render_template("home.html", stats=stats)
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        with get_db() as db, db.cursor() as cur:
            cur.execute("SELECT * FROM users WHERE username = %s",
                        (request.form["username"],))
            user = cur.fetchone()
        if user and check_password_hash(user["password_hash"], request.form["password"]):
            session.clear()
            session.update(user_id=user["id"], username=user["username"], role=user["role"])
            return redirect(url_for("home"))
        flash("Wrong username or password")
    return render_template("login.html")

@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect(url_for("login"))
def login_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapper

@app.route("/patients")
@login_required
def patients():
    q = request.args.get("q", "").strip()
    like = f"%{q}%"
    with get_db() as db, db.cursor() as cur:
        cur.execute(
            "SELECT id, first_name, last_name, gender, birthdate, city FROM patients "
            "WHERE CONCAT(first_name, ' ', last_name) LIKE %s "
            "ORDER BY last_name, first_name LIMIT 50", (like,))
        rows = cur.fetchall()
    return render_template("patients.html", patients=rows, q=q)
FIELDS = ["first_name", "last_name", "birthdate", "gender",
          "phone", "address", "city", "state", "zip"]

@app.route("/patients/new", methods=["GET", "POST"])
@app.route("/patients/<patient_id>/edit", methods=["GET", "POST"])
@login_required
def patient_form(patient_id=None):
    with get_db() as db, db.cursor() as cur:
        patient = {}
        if patient_id:
            cur.execute("SELECT * FROM patients WHERE id = %s", (patient_id,))
            patient = cur.fetchone()
            if not patient:
                abort(404)

        if request.method == "POST":
            patient = {f: request.form.get(f, "").strip() for f in FIELDS}
            if not all(patient[f] for f in ["first_name", "last_name", "birthdate"]):
                flash("First name, last name and birth date are required")
            elif patient["birthdate"] > date.today().isoformat():
                flash("Birth date cannot be in the future")
            else:
                values = [patient[f] or None for f in FIELDS]
                if patient_id:
                    sets = ", ".join(f"{f} = %s" for f in FIELDS)
                    cur.execute(f"UPDATE patients SET {sets} WHERE id = %s",
                                values + [patient_id])
                else:
                    names = ", ".join(["id"] + FIELDS)
                    marks = ", ".join(["%s"] * (len(FIELDS) + 1))
                    cur.execute(f"INSERT INTO patients ({names}) VALUES ({marks})",
                                [str(uuid4())] + values)
                db.commit()
                return redirect(url_for(
                    "patients", q=f"{patient['first_name']} {patient['last_name']}"))
    return render_template("patient_form.html", p=patient)
@app.route("/patients/<patient_id>")
@login_required
def patient_profile(patient_id):
    records = {}
    with get_db() as db, db.cursor() as cur:
        cur.execute("SELECT * FROM patients WHERE id = %s", (patient_id,))
        patient = cur.fetchone()
        if not patient:
            abort(404)

        if session["role"] == "doctor":
            queries = {
                "Visits": "SELECT DATE(e.start_time) AS date, e.description, e.reason, "
                          "p.name AS provider FROM encounters e "
                          "LEFT JOIN providers p ON p.id = e.provider_id "
                          "WHERE e.patient_id = %s ORDER BY e.start_time DESC",
                "Conditions": "SELECT start_date, stop_date, description FROM conditions "
                              "WHERE patient_id = %s ORDER BY start_date DESC",
                "Medications": "SELECT DATE(start_date) AS start_date, DATE(stop_date) AS stop_date, "
                               "description FROM medications "
                               "WHERE patient_id = %s ORDER BY medications.start_date DESC",
                "Allergies": "SELECT description, category, reaction, severity FROM allergies "
                             "WHERE patient_id = %s",
            }
            for title, sql in queries.items():
                cur.execute(sql, (patient_id,))
                records[title] = cur.fetchall()
    return render_template("profile.html", p=patient, records=records)
@app.route("/appointments")
@login_required
def appointments():
    with get_db() as db, db.cursor() as cur:
        cur.execute(
            "SELECT a.appointment_time, a.reason, p.first_name, p.last_name, "
            "d.name AS provider FROM appointments a "
            "JOIN patients p ON p.id = a.patient_id "
            "JOIN providers d ON d.id = a.provider_id "
            "WHERE a.appointment_time >= NOW() ORDER BY a.appointment_time")
        rows = cur.fetchall()
    return render_template("appointments.html", appointments=rows)

@app.route("/patients/<patient_id>/book", methods=["GET", "POST"])
@login_required
def book(patient_id):
    with get_db() as db, db.cursor() as cur:
        cur.execute("SELECT * FROM patients WHERE id = %s", (patient_id,))
        patient = cur.fetchone()
        if not patient:
            abort(404)
        if patient["deathdate"]:
            flash("This patient is recorded as deceased, so booking is not allowed")
            return redirect(url_for("patient_profile", patient_id=patient_id))

        if request.method == "POST":
            when = datetime.fromisoformat(request.form["time"])
            if when <= datetime.now() or when.minute not in (0, 30):
                flash("Pick a future time on the hour or half hour")
            else:
                try:
                    cur.execute(
                        "INSERT INTO appointments "
                        "(patient_id, provider_id, appointment_time, reason) "
                        "VALUES (%s, %s, %s, %s)",
                        (patient_id, request.form["provider"], when,
                         request.form.get("reason", "").strip()))
                    db.commit()
                    return redirect(url_for("appointments"))
                except pymysql.err.IntegrityError:
                    flash("That doctor is already booked at this time")

        cur.execute("SELECT id, name FROM providers ORDER BY name")
        providers = cur.fetchall()
    return render_template("book.html", p=patient, providers=providers)
@app.route("/dashboard")
@login_required
def dashboard():
    queries = {
        "Patients by gender":
            "SELECT COALESCE(gender, 'Not set') AS label, COUNT(*) AS total "
            "FROM patients GROUP BY label",
        "Visits per year (last 10 years in data)":
            "SELECT YEAR(start_time) AS label, COUNT(*) AS total "
            "FROM encounters GROUP BY label ORDER BY label DESC LIMIT 10",
        "Visit types":
            "SELECT encounter_class AS label, COUNT(*) AS total "
            "FROM encounters GROUP BY label ORDER BY total DESC",
    }
    if session["role"] == "doctor":
        queries["Top 10 conditions"] = (
            "SELECT description AS label, COUNT(*) AS total "
            "FROM conditions GROUP BY label ORDER BY total DESC LIMIT 10")

    charts = []
    with get_db() as db, db.cursor() as cur:
        for title, sql in queries.items():
            cur.execute(sql)
            rows = list(cur.fetchall())
            if title.startswith("Visits per year"):
                rows.reverse()
            charts.append({"title": title,
                           "labels": [r["label"] for r in rows],
                           "values": [r["total"] for r in rows]})
    return render_template("dashboard.html", charts=charts)
@app.route("/records/<kind>")
@login_required
def records(kind):
    who = "CONCAT(p.first_name, ' ', p.last_name) AS Patient"
    join = " x JOIN patients p ON p.id = x.patient_id "
    pages = {
        "today": f"SELECT x.appointment_time AS Time, {who}, x.reason AS Reason FROM appointments{join}"
                 "WHERE DATE(x.appointment_time) = CURDATE() ORDER BY x.appointment_time",
        "clinicians": "SELECT name AS Clinician, speciality AS Speciality FROM providers ORDER BY name",
        "visits": f"SELECT x.start_time AS Date, {who}, x.description AS Details FROM encounters{join}"
                  "ORDER BY x.start_time DESC",
    }
    for name in ["conditions", "medications", "allergies"]:
        pages[name] = (f"SELECT x.start_date AS Date, {who}, x.description AS Details "
                       f"FROM {name}{join}ORDER BY x.start_date DESC")
    if kind not in pages:
        abort(404)
    if kind not in ("today", "clinicians") and session["role"] != "doctor":
        abort(403)
    with get_db() as db, db.cursor() as cur:
        cur.execute(pages[kind] + " LIMIT 100")
        rows = cur.fetchall()
    title = "Today's visits" if kind == "today" else kind.capitalize()
    return render_template("records.html", title=title, rows=rows)

@app.route("/contact")
@login_required
def contact():
    return render_template("contact.html")

if __name__ == "__main__":
    app.run(debug=True, port=5001)