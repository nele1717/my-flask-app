# app.py - Free Fire Squad Hub (final)
import os, datetime, math
from flask import Flask, render_template, request, redirect, url_for, send_from_directory, flash, abort
from flask_sqlalchemy import SQLAlchemy
from werkzeug.utils import secure_filename

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
ALLOWED_EXTENSIONS = {"png","jpg","jpeg","gif","webp"}

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY","change-me-please")
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///" + os.path.join(BASE_DIR, "database.sqlite3")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024

db = SQLAlchemy(app)

# --------- Models ---------
class Update(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    player = db.Column(db.String(80), nullable=False)
    mode = db.Column(db.String(20), nullable=False)
    date_played = db.Column(db.Date, nullable=False)
    kills = db.Column(db.Integer, default=0)
    booyahs = db.Column(db.Integer, default=0)
    notes = db.Column(db.Text, default="")
    image_filename = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.datetime.utcnow)

class Scrim(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    date_played = db.Column(db.Date, nullable=False)
    scrims_played = db.Column(db.Integer, default=0)
    wins = db.Column(db.Integer, default=0)
    prize_money = db.Column(db.Float, default=0.0)
    created_at = db.Column(db.DateTime, default=datetime.datetime.utcnow)

class WeeklyArchive(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    week_start = db.Column(db.Date, nullable=False, unique=True)  # Monday of the week archived
    total_kills = db.Column(db.Integer, default=0)
    total_booyahs = db.Column(db.Integer, default=0)
    scrims_played = db.Column(db.Integer, default=0)
    total_prize = db.Column(db.Float, default=0.0)
    created_at = db.Column(db.DateTime, default=datetime.datetime.utcnow)

# --------- Routine (edit in code) ---------
WEEKLY_ROUTINE = [
    {"day": "Monday",    "plan": ["8 BR Ranked matches (safe play - reach Top 3).","3 TDM warmup matches.","Short debrief: what went right/wrong."]},
    {"day": "Tuesday",   "plan": ["8 BR Ranked matches (hot drop - aggressive).","Team target: 40 total kills.","Share 1 best move + 1 mistake."]},
    {"day": "Wednesday", "plan": ["Clutch Room: each player 5× 1v3 rounds.","Team 5× 2v4 rounds.","Focus on calm comms under pressure."]},
    {"day": "Thursday",  "plan": ["12 CS Ranked matches (move together).","Target: win 8+.","Review utility & trades."]},
    {"day": "Friday",    "plan": ["12 CS Ranked matches (fast rush).","Target: win 8+.","Practice timing & entries."]},
    {"day": "Saturday",  "plan": ["5 BR Custom (scrim style): rotate early, zone control.","Swap IGL every match."]},
    {"day": "Sunday",    "plan": ["Upload weekly history screenshots.","5 fun customs (shotgun/melee/pistol).","Watch 1 pro match and take notes."]},
]

ADMIN_PIN = "1717"  # change here if needed

# --------- Helpers ---------
def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

def monday_of(date):
    return date - datetime.timedelta(days=date.weekday())

def ensure_weekly_archived():
    """
    On first access of a new week, archive the previous week's totals.
    This function checks the latest archive; if last archived week < last_week_start,
    it will compute totals for that last week and store an archive record.
    """
    today = datetime.date.today()
    current_week_start = monday_of(today)
    # last week start
    last_week_start = current_week_start - datetime.timedelta(days=7)
    # check if last_week_start already archived
    exists = WeeklyArchive.query.filter_by(week_start=last_week_start).first()
    if exists:
        return
    # compute totals for last week: dates from last_week_start to last_week_start+6
    start = last_week_start
    end = last_week_start + datetime.timedelta(days=6)
    updates = Update.query.filter(Update.date_played >= start, Update.date_played <= end).all()
    scrims = Scrim.query.filter(Scrim.date_played >= start, Scrim.date_played <= end).all()
    total_kills = sum(u.kills for u in updates)
    total_booyahs = sum(u.booyahs for u in updates)
    scrims_played = sum(s.scrims_played for s in scrims)
    total_prize = sum(s.prize_money for s in scrims)
    # save archive
    arch = WeeklyArchive(week_start=start, total_kills=total_kills, total_booyahs=total_booyahs,
                         scrims_played=scrims_played, total_prize=total_prize)
    db.session.add(arch)
    db.session.commit()

# --------- Routes ---------
@app.route("/")
def index():
    # Auto-archive last week if needed (runs on first load each new week)
    try:
        ensure_weekly_archived()
    except Exception as e:
        # do not break the site for archive errors
        print("Archive error:", e)
    # compute this week's totals (Mon-Sun)
    today = datetime.date.today()
    week_start = monday_of(today)
    week_end = week_start + datetime.timedelta(days=6)
    updates = Update.query.filter(Update.date_played >= week_start, Update.date_played <= week_end).all()
    scrims = Scrim.query.filter(Scrim.date_played >= week_start, Scrim.date_played <= week_end).all()
    total_kills = sum(u.kills for u in updates)
    total_booyahs = sum(u.booyahs for u in updates)
    scrims_played = sum(s.scrims_played for s in scrims)
    total_prize = sum(s.prize_money for s in scrims)
    # list last 6 weeks for quick view
    archives = WeeklyArchive.query.order_by(WeeklyArchive.week_start.desc()).limit(6).all()
    return render_template("dashboard.html", week_start=week_start, week_end=week_end,
                           total_kills=total_kills, total_booyahs=total_booyahs,
                           scrims_played=scrims_played, total_prize=total_prize,
                           archives=archives)

@app.route("/routine")
def routine():
    today = datetime.date.today().strftime("%A")
    return render_template("routine.html", routine=WEEKLY_ROUTINE, today=today)

@app.route("/upload", methods=["GET","POST"])
def upload():
    if request.method == "POST":
        player = request.form.get("player","").strip()
        mode = request.form.get("mode","BR").strip()
        date_str = request.form.get("date_played","").strip()
        kills = int(request.form.get("kills","0") or 0)
        booyahs = int(request.form.get("booyahs","0") or 0)
        notes = request.form.get("notes","").strip()
        if not player:
            flash("Player name is required.","error")
            return redirect(request.url)
        try:
            dt = datetime.datetime.strptime(date_str, "%Y-%m-%d").date()
        except Exception:
            flash("Invalid date format.","error")
            return redirect(request.url)
        filename = None
        file = request.files.get("screenshot")
        if file and file.filename:
            if not allowed_file(file.filename):
                flash("Invalid file type.","error")
                return redirect(request.url)
            os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
            filename = datetime.datetime.utcnow().strftime("%Y%m%d%H%M%S_") + secure_filename(file.filename)
            file.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))
        upd = Update(player=player, mode=mode, date_played=dt, kills=kills, booyahs=booyahs, notes=notes, image_filename=filename)
        db.session.add(upd)
        db.session.commit()
        flash("Update uploaded!","success")
        return redirect(url_for("updates"))
    return render_template("upload.html", today=datetime.date.today().strftime("%Y-%m-%d"))

@app.route("/updates")
def updates():
    player = request.args.get("player","").strip()
    mode = request.args.get("mode","").strip()
    date_from = request.args.get("from","").strip()
    date_to = request.args.get("to","").strip()
    q = Update.query
    if player:
        q = q.filter(Update.player.ilike(f"%{player}%"))
    if mode:
        q = q.filter(Update.mode == mode)
    if date_from:
        try:
            dfrom = datetime.datetime.strptime(date_from, "%Y-%m-%d").date()
            q = q.filter(Update.date_played >= dfrom)
        except Exception:
            pass
    if date_to:
        try:
            dto = datetime.datetime.strptime(date_to, "%Y-%m-%d").date()
            q = q.filter(Update.date_played <= dto)
        except Exception:
            pass
    results = q.order_by(Update.date_played.desc(), Update.created_at.desc()).all()
    grouped = {}
    for r in results:
        key = r.date_played.strftime("%Y-%m-%d")
        grouped.setdefault(key, []).append(r)
    return render_template("updates.html", grouped=grouped, total=len(results), filters={"player":player,"mode":mode,"from":date_from,"to":date_to})

@app.route("/uploads/<path:filename>")
def uploaded_file(filename):
    return send_from_directory(app.config["UPLOAD_FOLDER"], filename)

@app.route("/scrims", methods=["GET","POST"])
def scrims():
    # Viewing is open to all
    scrims_list = Scrim.query.order_by(Scrim.date_played.desc()).all()
    total_scrims = sum(s.scrims_played for s in scrims_list)
    total_prize = sum(s.prize_money for s in scrims_list)
    # Admin POST uses PIN check
    if request.method == "POST":
        pin = request.form.get("pin","").strip()
        if pin != ADMIN_PIN:
            flash("Invalid admin PIN.","error")
            return redirect(url_for("scrims"))
        # parse fields
        date_str = request.form.get("date_played","").strip()
        try:
            dt = datetime.datetime.strptime(date_str, "%Y-%m-%d").date()
        except Exception:
            flash("Invalid date.","error")
            return redirect(url_for("scrims"))
        scrims_played = int(request.form.get("scrims_played","0") or 0)
        wins = int(request.form.get("wins","0") or 0)
        prize = float(request.form.get("prize_money","0") or 0)
        s = Scrim(date_played=dt, scrims_played=scrims_played, wins=wins, prize_money=prize)
        db.session.add(s)
        db.session.commit()
        flash("Scrim entry added.","success")
        return redirect(url_for("scrims"))
    return render_template("scrims.html", scrims=scrims_list, total_scrims=total_scrims, total_prize=total_prize)

@app.route("/archive")
def archive():
    archives = WeeklyArchive.query.order_by(WeeklyArchive.week_start.desc()).all()
    return render_template("archive.html", archives=archives)

@app.route("/initdb")
def initdb():
    db.create_all()
    return "DB initialized."

if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", 5000)), debug=True)
