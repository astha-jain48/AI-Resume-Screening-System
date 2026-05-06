from flask import Flask, render_template, request, redirect, url_for, session, Response
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
import pdfplumber
import re
import json
from collections import Counter
from datetime import datetime
from functools import wraps

from src.predict import predict_category
from src.matcher import match_score

app = Flask(__name__)
app.secret_key = "your_secret_key_here_change_in_production"  # Change this in production!
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///app.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

COMMON_SKILLS = {
    'python', 'java', 'sql', 'excel', 'powerbi', 'tableau', 'aws', 'azure', 'gcp',
    'machine', 'learning', 'ai', 'nlp', 'data', 'analytics', 'javascript', 'react',
    'node', 'django', 'flask', 'docker', 'kubernetes', 'communication', 'leadership',
    'management', 'project', 'scrum', 'agile', 'sales', 'marketing', 'finance',
    'accounting', 'customer', 'support', 'html', 'css'
}


class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), nullable=False, unique=True)
    password_hash = db.Column(db.String(256), nullable=False)
    company = db.Column(db.String(120))
    job_title = db.Column(db.String(120))
    department = db.Column(db.String(120))
    industry = db.Column(db.String(120))
    team_size = db.Column(db.String(50))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    screenings = db.relationship('Screening', backref='user', lazy=True)
    jd_templates = db.relationship('JDTemplate', backref='user', lazy=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Screening(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    category = db.Column(db.String(120))
    score = db.Column(db.Float)
    matched_skills = db.Column(db.Text)
    missing_skills = db.Column(db.Text)
    jd_title = db.Column(db.String(200))
    resume_text = db.Column(db.Text)

    def matched_skills_list(self):
        return json.loads(self.matched_skills or '[]')

    def missing_skills_list(self):
        return json.loads(self.missing_skills or '[]')


class JDTemplate(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    title = db.Column(db.String(120))
    content = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'logged_in' not in session:
            return redirect(url_for('login'))
        user = get_current_user()
        if user is None:
            session.clear()
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated


def get_current_user():
    user_id = session.get('user_id')
    if not user_id:
        return None
    return User.query.get(user_id)


def is_admin_user(user):
    if not user:
        return False
    return user.email and user.email.lower() == 'admin@resumeai.com'


def save_screening(user, category, score, matched_skills, missing_skills, jd_title, resume_text):
    if not user:
        return
    screening = Screening(
        user_id=user.id,
        category=category,
        score=round(score * 100, 2),
        matched_skills=json.dumps(matched_skills),
        missing_skills=json.dumps(missing_skills),
        jd_title=jd_title,
        resume_text=resume_text[:5000]
    )
    db.session.add(screening)
    db.session.commit()


with app.app_context():
    db.create_all()


def normalize_text(text):
    return re.sub(r'[^a-zA-Z0-9 ]', ' ', (text or '').lower())


def extract_skills(text):
    words = set(normalize_text(text).split())
    return sorted([skill for skill in COMMON_SKILLS if skill in words])


def get_jd_title(jd):
    text = normalize_text(jd)
    if not text.strip():
        return "Job Description"
    title = text.strip()[:60].strip()
    return title or "Job Description"


def update_screening_history(user, category, score, matched_skills, missing_skills, jd_title, resume_text=None):
    if user:
        save_screening(user, category, score, matched_skills, missing_skills, jd_title, resume_text)

    history = session.get('history', [])
    history.insert(0, {
        'timestamp': datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S'),
        'category': category,
        'score': round(score * 100, 2),
        'matched_skills': matched_skills,
        'missing_skills': missing_skills,
        'jd_title': jd_title,
    })
    session['history'] = history[:10]
    session['screenings'] = session.get('screenings', 0) + 1
    scores = session.get('scores', [])
    scores.append(score)
    session['scores'] = scores

@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        file = request.files["resume_file"]
        jd = request.form["jd"]

        if file:
            # Extract text from PDF
            with pdfplumber.open(file) as pdf:
                resume_text = ""
                for page in pdf.pages:
                    resume_text += page.extract_text() or ""

            category = predict_category(resume_text)
            score, matched_skills, missing_skills = match_score(resume_text, jd)

            # Store in session
            session['category'] = category
            session['score'] = score
            session['matched_skills'] = matched_skills
            session['missing_skills'] = missing_skills
            session['last_resume_text'] = resume_text

            update_screening_history(
                get_current_user(),
                category,
                score,
                matched_skills,
                missing_skills,
                get_jd_title(jd),
                resume_text,
            )

            return redirect(url_for('results'))

    return render_template("index.html")

@app.route("/results")
def results():
    category = session.get('category')
    score = session.get('score')
    matched_skills = session.get('matched_skills', [])
    missing_skills = session.get('missing_skills', [])
    return render_template("results.html", category=category, score=score, matched_skills=matched_skills, missing_skills=missing_skills)

@app.route("/dashboard")
@login_required
def dashboard():
    user = get_current_user()
    history = Screening.query.filter_by(user_id=user.id).order_by(Screening.timestamp.desc()).all()
    screenings = len(history)
    average_score = None
    top_category = None
    category = None
    score = None
    if screenings > 0:
        average_score = round(sum(entry.score for entry in history) / screenings, 2)
        category_counts = Counter(entry.category for entry in history)
        top_category = category_counts.most_common(1)[0][0]
        category = history[0].category
        score = history[0].score / 100.0 if history[0].score is not None else None

    return render_template(
        "dashboard.html",
        user_name=user.full_name,
        user_email=user.email,
        job_title=user.job_title or 'Not set',
        department=user.department or 'Not set',
        industry=user.industry or 'Not set',
        team_size=user.team_size or 'Not set',
        category=category,
        score=score,
        screenings=screenings,
        average_score=average_score,
        top_category=top_category,
        is_admin=is_admin_user(user),
    )

@app.route("/admin")
@login_required
def admin_panel():
    user = get_current_user()
    if not is_admin_user(user):
        return redirect(url_for('dashboard'))

    users = User.query.order_by(User.created_at.desc()).all()
    screenings = Screening.query.order_by(Screening.timestamp.desc()).all()

    return render_template(
        "admin.html",
        users=users,
        screenings=screenings,
        user_name=user.full_name,
    )

@app.route("/insights")
@login_required
def insights():
    user = get_current_user()
    latest = Screening.query.filter_by(user_id=user.id).order_by(Screening.timestamp.desc()).first()
    if latest:
        latest = {
            'timestamp': latest.timestamp.strftime('%Y-%m-%d %H:%M:%S'),
            'category': latest.category,
            'score': latest.score,
            'matched_skills': latest.matched_skills_list(),
            'missing_skills': latest.missing_skills_list(),
            'jd_title': latest.jd_title,
        }
    return render_template("insights.html", latest=latest)

@app.route("/candidate-pool")
@login_required
def candidate_pool():
    user = get_current_user()
    history = Screening.query.filter_by(user_id=user.id).order_by(Screening.timestamp.desc()).all()
    history_data = [
        {
            'timestamp': screening.timestamp.strftime('%Y-%m-%d %H:%M:%S'),
            'category': screening.category,
            'score': screening.score,
            'matched_skills': screening.matched_skills_list(),
            'missing_skills': screening.missing_skills_list(),
            'jd_title': screening.jd_title,
        }
        for screening in history
    ]
    return render_template("candidate_pool.html", history=history_data)

@app.route("/job-builder", methods=["GET", "POST"])
@login_required
def job_builder():
    user = get_current_user()
    templates = JDTemplate.query.filter_by(user_id=user.id).order_by(JDTemplate.created_at.desc()).all()
    if request.method == "POST":
        title = request.form.get('template_title')
        content = request.form.get('template_content')
        if title and content:
            template = JDTemplate(user_id=user.id, title=title, content=content)
            db.session.add(template)
            db.session.commit()
            templates.insert(0, template)

    return render_template("job_builder.html", templates=templates)

@app.route("/reports")
@login_required
def reports():
    user = get_current_user()
    history = Screening.query.filter_by(user_id=user.id).all()
    screenings = len(history)
    average_score = round(sum(entry.score for entry in history) / screenings, 2) if screenings else None
    category_counts = Counter(entry.category for entry in history)
    missing_counts = Counter(skill for entry in history for skill in entry.missing_skills_list())

    return render_template(
        "reports.html",
        screenings=screenings,
        average_score=average_score,
        category_counts=category_counts.most_common(5),
        missing_counts=missing_counts.most_common(5),
    )

@app.route("/reports/export")
@login_required
def export_reports():
    user = get_current_user()
    history = Screening.query.filter_by(user_id=user.id).order_by(Screening.timestamp.desc()).all()
    csv_lines = [
        ['Timestamp', 'JD Title', 'Category', 'Score', 'Matched Skills', 'Missing Skills']
    ]
    for entry in history:
        csv_lines.append([
            entry.timestamp.strftime('%Y-%m-%d %H:%M:%S'),
            entry.jd_title,
            entry.category,
            f"{entry.score}%",
            ", ".join(entry.matched_skills_list()),
            ", ".join(entry.missing_skills_list()),
        ])

    output = "\n".join([','.join([f'"{value}"' for value in row]) for row in csv_lines])
    return Response(
        output,
        mimetype='text/csv',
        headers={
            'Content-Disposition': 'attachment; filename=screening_reports.csv'
        }
    )

@app.route("/parser", methods=["GET", "POST"])
@login_required
def parser():
    parsed_text = None
    extracted_skills = []
    if request.method == "POST":
        file = request.files.get('resume_file')
        if file:
            with pdfplumber.open(file) as pdf:
                parsed_text = ""
                for page in pdf.pages:
                    parsed_text += page.extract_text() or ""
            extracted_skills = extract_skills(parsed_text)

    return render_template("parser.html", parsed_text=parsed_text, extracted_skills=extracted_skills)

@app.route("/home")
def home():
    return render_template("home.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        email = request.form.get("email")
        password = request.form.get("password")
        user = User.query.filter_by(email=email).first()
        if user and user.check_password(password):
            session['user_id'] = user.id
            session['user_email'] = user.email
            session['user_name'] = user.full_name
            session['logged_in'] = True
            return redirect(url_for("dashboard"))
        error = "Invalid email or password"
    return render_template("login.html", error=error)

@app.route("/register", methods=["GET", "POST"])
def register():
    error = None
    if request.method == "POST":
        full_name = request.form.get("full_name")
        email = request.form.get("email")
        company = request.form.get("company")
        password = request.form.get("password")
        confirm_password = request.form.get("confirm_password")
        if password != confirm_password:
            error = "Passwords do not match!"
        elif User.query.filter_by(email=email).first():
            error = "Email already registered."
        else:
            user = User(full_name=full_name, email=email, company=company)
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            session['user_id'] = user.id
            session['user_email'] = user.email
            session['user_name'] = user.full_name
            session['logged_in'] = True
            return redirect(url_for("welcome"))
    return render_template("register.html", error=error)

@app.route("/welcome", methods=["GET", "POST"])
@login_required
def welcome():
    user = get_current_user()
    if request.method == "POST":
        user.job_title = request.form.get("job_title")
        user.department = request.form.get("department")
        user.industry = request.form.get("industry")
        user.team_size = request.form.get("team_size")
        db.session.commit()
        session['job_title'] = user.job_title
        session['department'] = user.department
        session['industry'] = user.industry
        session['team_size'] = user.team_size
        return redirect(url_for("screening"))

    return render_template("welcome.html", user_name=user.full_name)

@app.route("/screening", methods=["GET", "POST"])
@login_required
def screening():
    user = get_current_user()
    if request.method == "POST":
        file = request.files.get("resume_file")
        jd = request.form.get("jd")

        if file:
            try:
                # Extract text from PDF
                with pdfplumber.open(file) as pdf:
                    resume_text = ""
                    for page in pdf.pages:
                        resume_text += page.extract_text() or ""

                category = predict_category(resume_text)
                score, matched_skills, missing_skills = match_score(resume_text, jd)

                # Store in session
                session['category'] = category
                session['score'] = score
                session['matched_skills'] = matched_skills
                session['missing_skills'] = missing_skills
                session['last_resume_text'] = resume_text

                update_screening_history(
                    user,
                    category,
                    score,
                    matched_skills,
                    missing_skills,
                    get_jd_title(jd),
                    resume_text,
                )

                return redirect(url_for('results'))
            except Exception as e:
                print(f"Error: {e}")

    return render_template("index.html")

@app.route("/settings", methods=["GET"])
def settings():
    # Check if user is logged in
    if 'logged_in' not in session:
        return redirect(url_for("login"))
    
    return render_template("settings.html")

@app.route("/logout", methods=["GET"])
def logout():
    session.clear()
    return redirect(url_for("index"))


if __name__ == "__main__":
    app.run(debug=True)