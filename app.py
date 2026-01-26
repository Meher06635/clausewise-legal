from dotenv import load_dotenv
import os
from flask import Flask, render_template, request, redirect, url_for, session, flash
from pydantic import ValidationError
from groq import Groq
import fitz  # PyMuPDF
from docx import Document

from models import db, User, History
from schemas import UserSignup, UserLogin

load_dotenv()

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "supersecretkey")
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get("DATABASE_URL", "sqlite:///clausewise.db")
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

with app.app_context():
    db.create_all()

GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "")
MODEL_NAME = os.environ.get("GROQ_MODEL", "llama-3.3-70b-versatile")
client = Groq(api_key=GROQ_API_KEY) if GROQ_API_KEY else None

# -------- Helpers --------
def extract_text_from_file(path: str) -> str:
    if path.lower().endswith(".pdf"):
        doc = fitz.open(path)
        return "\n".join(p.get_text() for p in doc).strip()
    if path.lower().endswith(".docx"):
        d = Document(path)
        return "\n".join(p.text for p in d.paragraphs if p.text.strip())
    raise ValueError("Unsupported file type (.pdf or .docx only)")

def groq_analyze(prompt: str) -> str:
    if not client:
        return "(Groq API key not set)"
    try:
        r = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                {"role": "system", "content": "You are a legal document analysis assistant."},
                {"role": "user", "content": prompt},
            ],
            temperature=0.3,
            max_tokens=500,
        )
        return r.choices[0].message.content
    except Exception as e:
        return f"Error communicating with AI: {str(e)}"

def analyze_document(text: str) -> tuple[str, str, str]:
    clause_prompt = "Provide a concise clause-by-clause explanation (max 3 sentences per clause):\n" + text
    risk_prompt = "Identify potential legal risks and compliance issues concisely (max 5 points):\n" + text
    summary_prompt = "Summarize the document in under 100 words:\n" + text
    return groq_analyze(clause_prompt), groq_analyze(risk_prompt), groq_analyze(summary_prompt)

# -------- Routes --------
@app.route("/")
def home():
    return render_template("index.html")

@app.route("/about")
def about():
    return render_template("about.html")

@app.route("/dashboard")
def dashboard():
    if "user_id" not in session:
        return redirect(url_for("login"))
    user = User.query.get(session["user_id"])
    return render_template("dashboard.html", username=user.username if user else "User")

@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        try:
            data = UserSignup(**request.form.to_dict())
            if User.query.filter_by(username=data.username).first() or \
               User.query.filter_by(email=data.email).first():
                flash("⚠️ Username or Email already exists.", "danger")
                return redirect(url_for("signup"))
            
            new_user = User(username=data.username, email=data.email)
            new_user.set_password(data.password)
            db.session.add(new_user)
            db.session.commit()
            
            flash("✅ Signup successful! Please log in.", "success")
            return redirect(url_for("login"))
        except ValidationError as e:
            for error in e.errors():
                msg = error['msg']
                loc = error['loc'][0]
                flash(f"Error in {loc}: {msg}", "danger")
        except Exception as e:
            flash(f"An error occurred: {str(e)}", "danger")
            
    return render_template("signup.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        identity = (request.form.get("username") or request.form.get("email") or "").strip().lower()
        password = request.form.get("password", "")
        
        user = User.query.filter((User.username == identity) | (User.email == identity)).first()
        
        if user and user.check_password(password):
            session["user_id"] = user.id
            session["username"] = user.username
            flash("✅ Logged in successfully!", "success")
            return redirect(url_for("dashboard"))
        
        flash("❌ Invalid credentials.", "danger")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    flash("✅ Logged out successfully.", "success")
    return redirect(url_for("home"))

@app.route("/upload", methods=["GET", "POST"])
def upload():
    if "user_id" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":
        if not GROQ_API_KEY or GROQ_API_KEY == "your_groq_api_key_here":
            flash("⚠️ Groq API key is not set. Please configure it in the .env file.", "warning")
            return redirect(url_for("upload"))
            
        file = request.files.get("document")
        if not file or not file.filename:
            flash("Please choose a file.", "warning")
            return redirect(url_for("upload"))
        
        uploads_dir = os.path.join(app.root_path, "uploads")
        os.makedirs(uploads_dir, exist_ok=True)
        path = os.path.join(uploads_dir, file.filename)
        file.save(path)
        
        try:
            text = extract_text_from_file(path)
            clause, risks, summary = analyze_document(text)
            
            new_history = History(
                user_id=session["user_id"],
                filename=file.filename,
                clause=clause,
                risks=risks,
                summary=summary
            )
            db.session.add(new_history)
            db.session.commit()
            
            return redirect(url_for("history_detail", history_id=new_history.id))
        except Exception as e:
            flash(f"Error: {str(e)}", "danger")

    history = History.query.filter_by(user_id=session["user_id"]).order_by(History.created_at.desc()).all()
    return render_template("upload.html", history=history)

@app.route("/history")
def history_list():
    if "user_id" not in session:
        return redirect(url_for("login"))
    history = History.query.filter_by(user_id=session["user_id"]).order_by(History.created_at.desc()).all()
    return render_template("history.html", history=history)

@app.route("/history/<int:history_id>")
def history_detail(history_id):
    if "user_id" not in session:
        return redirect(url_for("login"))
    
    item = History.query.filter_by(id=history_id, user_id=session["user_id"]).first_or_404()
    
    return render_template(
        "result.html",
        filename=item.filename,
        clause_result=item.clause,
        risk_result=item.risks,
        summary_result=item.summary,
        uploaded_at=item.created_at.strftime("%Y-%m-%d %H:%M:%S"),
    )

@app.route("/history/delete/<int:history_id>", methods=["POST"])
def delete_history(history_id):
    if "user_id" not in session:
        return redirect(url_for("login"))
    
    item = History.query.filter_by(id=history_id, user_id=session["user_id"]).first()
    if item:
        db.session.delete(item)
        db.session.commit()
        flash("🗑️ Analysis deleted.", "success")
    
    return redirect(url_for("history_list"))

if __name__ == "__main__":
    app.run(debug=True)
