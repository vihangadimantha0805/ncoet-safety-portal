from flask import Flask, render_template_string, request, redirect, url_for, session, send_file
import qrcode
import base64
import os
import csv
from io import BytesIO
from datetime import datetime

app = Flask(__name__)
app.secret_key = "ncoet_safety_secret_key"

INSTRUCTOR_USER = "admin"
INSTRUCTOR_PASS = "1234"
CSV_FILE = os.path.join(app.root_path, "passed_students.csv")

# Workshop Machines Database for AR / Machine QR Tags
MACHINES = {
    "LATHE-01": {
        "name": "Center Lathe Machine",
        "code": "LATHE-01",
        "danger_level": "HIGH RISK - ROTATING PARTS",
        "ppe": ["Safety Goggles", "Closed-Toe Safety Shoes", "Fitted Overalls (No Loose Sleeves)", "No Gloves Near Chuck"],
        "before_start": [
            "Ensure chuck key is removed from the chuck immediately.",
            "Check tool post and workpiece are tightly clamped.",
            "Verify safety guard is closed and emergency stop is accessible."
        ],
        "emergency": "Press the RED Foot Brake / Emergency Stop button immediately if workpiece loosens."
    },
    "DRILL-02": {
        "name": "Pillar Drilling Machine",
        "code": "DRILL-02",
        "danger_level": "MEDIUM-HIGH RISK - FLYING CHIPS",
        "ppe": ["Safety Goggles", "Safety Shoes", "Hair Tied Back / Cap"],
        "before_start": [
            "Clamp the workpiece firmly in a machine vice (never hold by hand).",
            "Remove the chuck key before switching on power.",
            "Select the correct spindle speed for the drill bit size."
        ],
        "emergency": "Hit the front RED Mushroom Stop button and wait for spindle to stop completely."
    },
    "GRIND-03": {
        "name": "Pedestal / Bench Grinder",
        "code": "GRIND-03",
        "danger_level": "HIGH RISK - SPARKS & WHEEL BURST",
        "ppe": ["Full Face Shield / Goggles", "Safety Shoes", "Ear Protection"],
        "before_start": [
            "Inspect grinding wheel for cracks before starting.",
            "Check tool rest gap is within 2mm - 3mm of the wheel.",
            "Stand to the side of the wheel for 30 seconds after switching on."
        ],
        "emergency": "Switch off main isolator and step away from the line of rotation."
    },
    "WELD-04": {
        "name": "Electric Arc Welding Bay",
        "code": "WELD-04",
        "danger_level": "HIGH RISK - UV RADIATION & FUMES",
        "ppe": ["Auto-Darkening Welding Helmet", "Leather Welding Gloves & Apron", "Safety Shoes"],
        "before_start": [
            "Switch on the fume extraction hood.",
            "Ensure welding curtains are closed to protect nearby students.",
            "Check earth clamp connection and inspect cables for damage."
        ],
        "emergency": "Turn off welding machine power switch and use CO2 / Dry Powder extinguisher if fire occurs."
    }
}

def load_students():
    students = {}
    if os.path.exists(CSV_FILE):
        with open(CSV_FILE, mode="r", newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                students[row["reg_no"]] = {
                    "name": row["name"],
                    "score": row["score"],
                    "date": row["date"]
                }
    return students

def save_student(reg_no, name, score, date):
    students = load_students()
    students[reg_no] = {"name": name, "score": score, "date": date}
    with open(CSV_FILE, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["reg_no", "name", "score", "date"])
        writer.writeheader()
        for r, info in students.items():
            writer.writerow({"reg_no": r, "name": info["name"], "score": info["score"], "date": info["date"]})

def make_qr_b64(url):
    qr = qrcode.QRCode(version=1, box_size=10, border=3)
    qr.add_data(url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    buf = BytesIO()
    img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("utf-8")

def get_college_assets():
    static_dir = os.path.join(app.root_path, 'static')
    badge_url = None
    images = []
    if os.path.exists(static_dir):
        for f in sorted(os.listdir(static_dir)):
            if f.lower().startswith('badge') and f.lower().endswith(('.png', '.jpg', '.jpeg', '.webp')):
                badge_url = f"/static/{f}"
            elif f.lower().endswith(('.png', '.jpg', '.jpeg', '.webp')):
                images.append(f"/static/{f}")
    while len(images) < 3:
        images.append(f"https://via.placeholder.com/300x165?text=NCoET+Campus+{len(images)+1}")
    return badge_url, images[:3]

# --- 1. STUDENT PORTAL HTML ---
STUDENT_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>National College of Education on Technology - Safety Portal</title>
    <style>
        * { box-sizing: border-box; }
        body { font-family: 'Segoe UI', sans-serif; background-color: #f3f4f6; margin: 0; padding: 0; color: #1f2937; }
        .navbar { background: linear-gradient(90deg, #0f172a, #1e3a8a); color: white; padding: 12px 20px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px; box-shadow: 0 3px 10px rgba(0,0,0,0.2); }
        .brand { display: flex; align-items: center; gap: 12px; }
        .brand img { width: 44px; height: 44px; object-fit: contain; background: white; border-radius: 50%; padding: 3px; border: 2px solid #fbbf24; flex-shrink: 0; }
        .brand-title { font-size: 17px; font-weight: bold; line-height: 1.2; }
        .navbar a { color: #fbbf24; text-decoration: none; font-weight: bold; border: 1px solid #fbbf24; padding: 6px 12px; border-radius: 6px; font-size: 13px; white-space: nowrap; transition: all 0.3s ease; }
        .navbar a:hover { background: #fbbf24; color: #0f172a; }
        
        .container { max-width: 850px; margin: 20px auto; background: white; padding: 25px; border-radius: 12px; box-shadow: 0 4px 15px rgba(0,0,0,0.08); width: 94%; }
        h1 { color: #1e3a8a; text-align: center; margin-bottom: 6px; font-size: 26px; }
        .faculty-subtitle { text-align: center; color: #b45309; margin-bottom: 22px; font-weight: 800; font-size: 16px; text-transform: uppercase; letter-spacing: 1.2px; }
        
        .gallery { display: grid; grid-template-columns: repeat(3, 1fr); gap: 15px; margin-bottom: 28px; }
        .img-card { overflow: hidden; border-radius: 10px; border: 2px solid #e5e7eb; box-shadow: 0 4px 8px rgba(0,0,0,0.08); transition: transform 0.4s ease, box-shadow 0.4s ease, border-color 0.4s ease; }
        .img-card:hover { transform: translateY(-6px); box-shadow: 0 12px 20px rgba(30, 58, 138, 0.22); border-color: #f59e0b; }
        .img-card img { width: 100%; height: 165px; object-fit: cover; display: block; transition: transform 0.6s ease; }
        .img-card:hover img { transform: scale(1.1); }

        .section { margin-bottom: 25px; padding: 20px; border: 1px solid #e5e7eb; border-radius: 10px; background: #f9fafb; }
        h2 { color: #111827; border-bottom: 2px solid #f59e0b; padding-bottom: 8px; margin-top: 0; font-size: 20px; }
        .rules-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 15px; }
        .rule-box { background: white; padding: 15px; border-radius: 8px; border-left: 4px solid #f59e0b; box-shadow: 0 1px 3px rgba(0,0,0,0.05); }
        .rule-box ul { padding-left: 18px; margin-bottom: 0; }
        .rule-box li { margin-bottom: 6px; }
        
        .highlight-banner { background: linear-gradient(90deg, #fef3c7, #fde68a); color: #92400e; border-left: 5px solid #d97706; padding: 12px 16px; border-radius: 8px; font-weight: 600; margin-bottom: 18px; font-size: 15px; box-shadow: 0 2px 5px rgba(217, 119, 6, 0.12); }

        .form-group { margin-bottom: 15px; }
        label { font-weight: bold; display: block; margin-bottom: 6px; }
        input[type="text"] { width: 100%; padding: 12px; border: 1px solid #d1d5db; border-radius: 6px; font-size: 15px; }
        .question { background: white; padding: 15px; border-radius: 8px; margin-bottom: 12px; border: 1px solid #e5e7eb; line-height: 1.6; }
        button.submit-btn { background-color: #d97706; color: white; border: none; padding: 14px; font-size: 16px; border-radius: 8px; cursor: pointer; font-weight: bold; width: 100%; transition: background 0.3s ease; }
        button.submit-btn:hover { background-color: #b45309; }
        
        .passport-card { background: linear-gradient(135deg, #1e3a8a, #2563eb); color: white; padding: 22px; border-radius: 12px; margin-top: 25px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 20px; }
        .badge { background: #10b981; color: white; padding: 5px 12px; border-radius: 20px; font-weight: bold; font-size: 12px; display: inline-block; }
        .dl-btn { display: inline-block; margin-top: 8px; background: #10b981; color: white; text-decoration: none; padding: 8px 14px; border-radius: 6px; font-size: 13px; font-weight: bold; }
        .dl-btn:hover { background: #059669; }
        .error { background: #fee2e2; color: #b91c1c; padding: 15px; border-radius: 8px; margin-top: 15px; font-weight: bold; }

        @media (max-width: 650px) {
            .navbar { justify-content: center; text-align: center; }
            .brand { justify-content: center; }
            .container { padding: 16px; width: 96%; margin: 12px auto; }
            h1 { font-size: 21px; }
            .faculty-subtitle { font-size: 14px; }
            .gallery { grid-template-columns: 1fr; gap: 12px; }
            .img-card img { height: 180px; }
            .rules-grid { grid-template-columns: 1fr; }
            .section { padding: 14px; }
            .passport-card { flex-direction: column; text-align: center; }
        }
    </style>
</head>
<body>

<div class="navbar">
    <div class="brand">
        {% if badge_url %}
            <img src="{{ badge_url }}" alt="College Badge">
        {% else %}
            <span style="font-size: 28px;">🎓</span>
        {% endif %}
        <span class="brand-title">National College of Education on Technology</span>
    </div>
    <div>
        <a href="/instructor">🔐 Instructor Login</a>
    </div>
</div>

<div class="container">
    <h1>Workshop Safety Induction & E-Passport</h1>
    <div class="faculty-subtitle">Faculty of Engineering Technology</div>

    <div class="gallery">
        {% for img_url in images %}
            <div class="img-card">
                <img src="{{ img_url }}" alt="NCoET Campus">
            </div>
        {% endfor %}
    </div>

    <div class="section">
        <h2>📖 1. Mandatory Workshop Safety Rules</h2>
        <div class="rules-grid">
            <div class="rule-box">
                <h3>👕 PPE Requirements</h3>
                <ul>
                    <li><b>Safety Shoes:</b> Mandatory at all times.</li>
                    <li><b>Safety Goggles:</b> Required for drilling, grinding & lathe work.</li>
                    <li><b>Fitted Clothing:</b> No loose sleeves or jewelry.</li>
                </ul>
            </div>
            <div class="rule-box">
                <h3>⚠️ Machine & Fire Safety</h3>
                <ul>
                    <li><b>Permission:</b> Ask instructor before using machines.</li>
                    <li><b>Emergency Stop:</b> Know the red stop button location.</li>
                    <li><b>5S Cleanliness:</b> Keep work areas oil & clutter-free.</li>
                </ul>
            </div>
        </div>
    </div>

    <div class="section">
        <h2>📝 2. Safety Assessment & Passport Generator</h2>
        <div class="highlight-banner">
            🎯 Score at least <b>4 out of 5 (80%)</b> to unlock your Digital Safety Passport.
        </div>
        <form method="POST" action="/submit">
            <div class="form-group">
                <label>Full Name:</label>
                <input type="text" name="name" placeholder="e.g., w.r.a.v.d.prashad" required>
            </div>
            <div class="form-group">
                <label>Registration Number:</label>
                <input type="text" name="reg_no" placeholder="e.g., et/m/97" required>
            </div>

            <div class="question">
                <label>1. What footwear is mandatory inside the engineering workshop?</label>
                <input type="radio" name="q1" value="a" required> Sandals or slippers<br>
                <input type="radio" name="q1" value="b"> Closed-toe safety shoes<br>
                <input type="radio" name="q1" value="c"> Running shoes
            </div>

            <div class="question">
                <label>2. When should you wear safety goggles?</label>
                <input type="radio" name="q2" value="a" required> Only when the instructor is watching<br>
                <input type="radio" name="q2" value="b"> When operating cutting, drilling, or grinding machines<br>
                <input type="radio" name="q2" value="c"> Never
            </div>

            <div class="question">
                <label>3. What should you do before cleaning or adjusting a machine?</label>
                <input type="radio" name="q3" value="a" required> Turn off power and wait for it to stop completely<br>
                <input type="radio" name="q3" value="b"> Slow it down with your hand<br>
                <input type="radio" name="q3" value="c"> Keep it running at low speed
            </div>

            <div class="question">
                <label>4. Why are loose clothing and jewelry dangerous in a workshop?</label>
                <input type="radio" name="q4" value="a" required> They might get dirty<br>
                <input type="radio" name="q4" value="b"> They can get caught in rotating machine parts<br>
                <input type="radio" name="q4" value="c"> They look unprofessional
            </div>

            <div class="question">
                <label>5. Which fire extinguisher is used for electrical fires?</label>
                <input type="radio" name="q5" value="a" required> Water extinguisher<br>
                <input type="radio" name="q5" value="b"> CO2 or Dry Powder extinguisher<br>
                <input type="radio" name="q5" value="c"> Wet cloth
            </div>

            <button type="submit" class="submit-btn">Submit & Generate Safety Passport</button>
        </form>

        {% if result %}
            {% if result.passed %}
                <div class="passport-card">
                    <div>
                        <span class="badge">✅ CERTIFIED SAFE TO ENTER</span>
                        <h3 style="margin: 12px 0;">OFFICIAL DIGITAL SAFETY PASSPORT</h3>
                        <p><b>Name:</b> {{ result.name }}</p>
                        <p><b>Reg No:</b> {{ result.reg_no }}</p>
                        <p><b>Score:</b> {{ result.score }}/5</p>
                        <p><b>Issued On:</b> {{ result.date }}</p>
                    </div>
                    <div style="text-align: center; background: white; padding: 14px; border-radius: 10px; color: black; margin: auto;">
                        <img src="data:image/png;base64,{{ result.qr_img }}" width="150" height="150"><br>
                        <a href="data:image/png;base64,{{ result.qr_img }}" download="Safety_Passport_QR.png" class="dl-btn">⬇️ Download QR Code</a>
                    </div>
                </div>
            {% else %}
                <div class="error">❌ {{ result.message }}</div>
            {% endif %}
        {% endif %}
    </div>
</div>
</body>
</html>
"""

# --- 2. MOBILE SMART/AR MACHINE GUIDE VIEW ---
MACHINE_SCAN_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{ machine.name }} - Safety Guide</title>
    <style>
        * { box-sizing: border-box; }
        body { font-family: 'Segoe UI', sans-serif; background: #0f172a; color: #1f2937; margin: 0; padding: 15px; }
        .card { background: white; max-width: 450px; margin: 0 auto; border-radius: 16px; overflow: hidden; box-shadow: 0 10px 25px rgba(0,0,0,0.4); }
        .top-bar { background: #dc2626; color: white; padding: 14px; text-align: center; font-weight: bold; font-size: 13px; letter-spacing: 1px; }
        .content { padding: 22px; }
        h1 { margin: 0 0 5px 0; color: #1e3a8a; font-size: 22px; }
        .code { color: #6b7280; font-weight: bold; font-size: 13px; margin-bottom: 18px; }
        .box { background: #f8fafc; border-left: 4px solid #f59e0b; padding: 12px 15px; border-radius: 8px; margin-bottom: 15px; }
        .box h3 { margin: 0 0 8px 0; font-size: 15px; color: #0f172a; }
        .box ul { margin: 0; padding-left: 18px; font-size: 14px; }
        .box li { margin-bottom: 5px; }
        .emerg { background: #fee2e2; border-left: 4px solid #dc2626; color: #991b1b; padding: 12px 15px; border-radius: 8px; font-size: 14px; font-weight: 600; }
    </style>
</head>
<body>
    <div class="card">
        <div class="top-bar">⚠️ {{ machine.danger_level }}</div>
        <div class="content">
            <h1>{{ machine.name }}</h1>
            <div class="code">Machine ID: {{ machine.code }} • Faculty of Engineering Technology</div>
            
            <div class="box">
                <h3>🦺 Mandatory PPE Required</h3>
                <ul>
                    {% for item in machine.ppe %}
                        <li><b>{{ item }}</b></li>
                    {% endfor %}
                </ul>
            </div>

            <div class="box" style="border-left-color: #2563eb;">
                <h3>✅ Pre-Start Safety Checklist</h3>
                <ul>
                    {% for step in machine.before_start %}
                        <li>{{ step }}</li>
                    {% endfor %}
                </ul>
            </div>

            <div class="emerg">
                🚨 EMERGENCY ACTION:<br>{{ machine.emergency }}
            </div>
        </div>
    </div>
</body>
</html>
"""

# --- 3. MOBILE QR SCAN VERIFICATION PAGE HTML ---
VERIFY_PAGE_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Passport Verification</title>
    <style>
        * { box-sizing: border-box; }
        body { font-family: 'Segoe UI', sans-serif; background: #0f172a; color: white; display: flex; justify-content: center; align-items: center; min-height: 100vh; margin: 0; padding: 15px; }
        .card { background: white; color: #1f2937; max-width: 400px; width: 100%; border-radius: 16px; padding: 25px; text-align: center; box-shadow: 0 10px 25px rgba(0,0,0,0.3); }
        .icon-ok { font-size: 60px; color: #10b981; }
        .icon-no { font-size: 60px; color: #ef4444; }
        .status-ok { background: #d1fae5; color: #065f46; padding: 8px 16px; border-radius: 20px; font-weight: bold; display: inline-block; margin: 10px 0; font-size: 14px; }
        .status-no { background: #fee2e2; color: #991b1b; padding: 8px 16px; border-radius: 20px; font-weight: bold; display: inline-block; margin: 10px 0; font-size: 14px; }
        .details { text-align: left; background: #f8fafc; padding: 15px; border-radius: 10px; margin-top: 18px; border: 1px solid #e2e8f0; }
        .details p { margin: 8px 0; font-size: 14px; word-break: break-word; }
    </style>
</head>
<body>
    <div class="card">
        {% if valid %}
            <div class="icon-ok">✔</div>
            <div class="status-ok">VERIFIED SAFETY PASSPORT</div>
            <h2 style="margin: 5px 0; font-size: 20px;">Authorized for Workshop</h2>
            <div class="details">
                <p><b>Student Name:</b> {{ student.name }}</p>
                <p><b>Reg No:</b> {{ reg_no }}</p>
                <p><b>Assessment Score:</b> {{ student.score }}</p>
                <p><b>Issued Date:</b> {{ student.date }}</p>
                <p><b>Faculty:</b> Faculty of Engineering Technology</p>
            </div>
        {% else %}
            <div class="icon-no">✖</div>
            <div class="status-no">INVALID / NOT VERIFIED</div>
            <h2>Access Denied</h2>
            <p>No valid safety induction record found for <b>{{ reg_no }}</b>.</p>
        {% endif %}
    </div>
</body>
</html>
"""

# --- 4. INSTRUCTOR LOGIN & DASHBOARD HTML ---
INSTRUCTOR_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Instructor Portal - NCoET</title>
    <style>
        * { box-sizing: border-box; }
        body { font-family: 'Segoe UI', sans-serif; background: #f3f4f6; margin: 0; padding: 0; color: #1f2937; }
        .navbar { background: #111827; color: white; padding: 14px 20px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px; }
        .navbar a { color: #93c5fd; text-decoration: none; font-weight: bold; font-size: 14px; }
        .container { max-width: 850px; margin: 25px auto; background: white; padding: 25px; border-radius: 12px; box-shadow: 0 4px 12px rgba(0,0,0,0.1); width: 94%; }
        input { width: 100%; padding: 11px; margin: 8px 0 15px 0; border: 1px solid #ccc; border-radius: 6px; font-size: 15px; }
        button { background: #2563eb; color: white; border: none; padding: 12px 20px; border-radius: 6px; font-weight: bold; cursor: pointer; width: 100%; font-size: 15px; }
        .btn-green { display: inline-block; background: #10b981; color: white; text-decoration: none; padding: 9px 15px; border-radius: 6px; font-weight: bold; font-size: 13px; }
        .btn-amber { display: inline-block; background: #d97706; color: white; border: none; padding: 9px 15px; border-radius: 6px; font-weight: bold; font-size: 13px; cursor: pointer; width: auto; }
        .table-wrap { overflow-x: auto; margin-top: 15px; }
        table { width: 100%; border-collapse: collapse; min-width: 500px; }
        th, td { border: 1px solid #e5e7eb; padding: 10px; text-align: left; font-size: 14px; }
        th { background: #1e3a8a; color: white; }
        .logout { background: #dc2626; padding: 6px 12px; border-radius: 5px; color: white !important; }
        
        .machine-section { margin-top: 35px; padding-top: 25px; border-top: 2px dashed #cbd5e1; }
        .tag-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 18px; margin-top: 15px; }
        .tag-card { background: #f8fafc; border: 2px solid #1e3a8a; border-radius: 12px; padding: 16px; text-align: center; }
        .tag-header { background: #f59e0b; color: #0f172a; font-weight: 900; padding: 5px; border-radius: 5px; font-size: 12px; margin-bottom: 8px; }
        .tag-card h4 { margin: 6px 0 3px 0; color: #1e3a8a; font-size: 17px; }
        .tag-code { font-size: 12px; font-weight: bold; color: #64748b; margin-bottom: 10px; }
        @media (max-width: 650px) { .tag-grid { grid-template-columns: 1fr; } }
        @media print {
            .navbar, .no-print { display: none !important; }
            .container { box-shadow: none; width: 100%; margin: 0; padding: 0; }
            .machine-section { border-top: none; margin-top: 0; padding-top: 0; }
        }
    </style>
</head>
<body>
<div class="navbar">
    <div><b>🔐 Instructor Verification & Control Portal</b></div>
    <div>
        <a href="/" style="margin-right: 12px;">🏠 Student Portal</a>
        {% if logged_in %}<a href="/logout" class="logout">Logout</a>{% endif %}
    </div>
</div>

<div class="container">
    {% if not logged_in %}
        <h2>Instructor Login</h2>
        <p>Please enter instructor credentials to access student records and machine QR tags.</p>
        {% if error %}<p style="color: red; font-weight: bold;">{{ error }}</p>{% endif %}
        <form method="POST" action="/instructor">
            <label>Username:</label>
            <input type="text" name="username" placeholder="admin" required>
            <label>Password:</label>
            <input type="password" name="password" placeholder="1234" required>
            <button type="submit">Login to Portal</button>
        </form>
    {% else %}
        <div class="no-print">
            <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px;">
                <div>
                    <h2 style="margin:0;">📋 Certified Students Database</h2>
                    <p style="margin:5px 0;">Total Certified Students: <b>{{ students|length }}</b></p>
                </div>
                {% if students %}
                    <a href="/download_csv" class="btn-green">📥 Download Excel / CSV</a>
                {% endif %}
            </div>
            
            <form method="POST" action="/instructor_check" style="background: #f8fafc; padding: 15px; border-radius: 8px; margin: 15px 0;">
                <label>Quick Manual Check (Registration No):</label>
                <input type="text" name="check_reg" placeholder="e.g., et/m/97" required>
                <button type="submit">Check Status</button>
                {% if check_msg %}<p style="font-weight: bold; margin-top: 10px;">{{ check_msg }}</p>{% endif %}
            </form>

            {% if students %}
                <div class="table-wrap">
                    <table>
                        <tr><th>Reg No</th><th>Student Name</th><th>Score</th><th>Issued Date</th><th>Live Card</th></tr>
                        {% for reg, info in students.items() %}
                        <tr>
                            <td><b>{{ reg }}</b></td>
                            <td>{{ info.name }}</td>
                            <td>{{ info.score }}</td>
                            <td>{{ info.date }}</td>
                            <td><a href="/verify_qr/{{ reg }}" target="_blank">View Card</a></td>
                        </tr>
                        {% endfor %}
                    </table>
                </div>
            {% else %}
                <p>No students have completed the safety induction yet.</p>
            {% endif %}
        </div>

        <!-- HIDDEN MACHINE QR TAGS -->
        <div class="machine-section">
            <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px;" class="no-print">
                <div>
                    <h2 style="margin:0; color:#1e3a8a;">🏭 Workshop Machine AR / QR Safety Tags</h2>
                    <p style="margin:5px 0; color:#4b5563; font-size:14px;">Print and attach these stickers onto workshop machines. Students can scan them directly at the machine.</p>
                </div>
                <button class="btn-amber" onclick="window.print()">🖨️ Print Machine QR Tags</button>
            </div>

            <div class="tag-grid">
                {% for m in machines %}
                <div class="tag-card">
                    <div class="tag-header">⚠️ SCAN BEFORE OPERATING MACHINE</div>
                    <h4>{{ m.name }}</h4>
                    <div class="tag-code">ID: {{ m.code }} • NCoET Engineering Workshop</div>
                    <img src="data:image/png;base64,{{ m.qr_b64 }}" width="145" height="145">
                    <div style="font-size:11px; font-weight:bold; color:#334155; margin-top:6px;">📱 Scan with Phone Camera for Live PPE & Safety Guide</div>
                </div>
                {% endfor %}
            </div>
        </div>
    {% endif %}
</div>
</body>
</html>
"""

def get_base_url():
    """Automatically detects the live HTTPS Render domain or local URL"""
    return request.host_url.rstrip('/')

def get_machine_tags_list():
    base = get_base_url()
    machine_list = []
    for code, data in MACHINES.items():
        url = f"{base}/machine/{code}"
        machine_list.append({
            "name": data["name"],
            "code": code,
            "qr_b64": make_qr_b64(url)
        })
    return machine_list

@app.route("/")
def home():
    badge_url, images = get_college_assets()
    return render_template_string(STUDENT_HTML, badge_url=badge_url, images=images)

@app.route("/machine/<code>")
def machine_detail(code):
    m = MACHINES.get(code.upper())
    if not m:
        return "Machine not found", 404
    return render_template_string(MACHINE_SCAN_HTML, machine=m)

@app.route("/submit", methods=["POST"])
def submit():
    badge_url, images = get_college_assets()
    name = request.form.get("name")
    reg_no = request.form.get("reg_no").upper().strip()
    score = 0
    if request.form.get("q1") == "b": score += 1
    if request.form.get("q2") == "b": score += 1
    if request.form.get("q3") == "a": score += 1
    if request.form.get("q4") == "b": score += 1
    if request.form.get("q5") == "b": score += 1

    if score >= 4:
        issue_date = datetime.now().strftime("%Y-%m-%d %H:%M")
        save_student(reg_no, name, f"{score}/5", issue_date)
        qr_url = f"{get_base_url()}/verify_qr/{reg_no}"
        res = {"passed": True, "name": name, "reg_no": reg_no, "score": score, "date": issue_date, "qr_img": make_qr_b64(qr_url)}
    else:
        res = {"passed": False, "message": f"You scored {score}/5. Minimum 4/5 required. Please try again!"}
        
    return render_template_string(STUDENT_HTML, result=res, badge_url=badge_url, images=images)

@app.route("/verify_qr/<path:reg_no>")
def verify_qr(reg_no):
    reg_clean = reg_no.upper().strip()
    students = load_students()
    if reg_clean in students:
        return render_template_string(VERIFY_PAGE_HTML, valid=True, reg_no=reg_clean, student=students[reg_clean])
    else:
        return render_template_string(VERIFY_PAGE_HTML, valid=False, reg_no=reg_clean)

@app.route("/instructor", methods=["GET", "POST"])
def instructor():
    if request.method == "POST":
        if request.form.get("username") == INSTRUCTOR_USER and request.form.get("password") == INSTRUCTOR_PASS:
            session["instructor_logged_in"] = True
            return redirect(url_for("instructor"))
        else:
            return render_template_string(INSTRUCTOR_HTML, logged_in=False, error="Invalid Username or Password!")
    return render_template_string(
        INSTRUCTOR_HTML,
        logged_in=session.get("instructor_logged_in", False),
        students=load_students(),
        machines=get_machine_tags_list()
    )

@app.route("/instructor_check", methods=["POST"])
def instructor_check():
    if not session.get("instructor_logged_in"):
        return redirect(url_for("instructor"))
    reg = request.form.get("check_reg").upper().strip()
    students = load_students()
    if reg in students:
        msg = f"✅ VERIFIED: {students[reg]['name']} ({reg}) is certified safe."
    else:
        msg = f"⛔ NOT VERIFIED: No record found for {reg}."
    return render_template_string(
        INSTRUCTOR_HTML,
        logged_in=True,
        students=students,
        machines=get_machine_tags_list(),
        check_msg=msg
    )

@app.route("/download_csv")
def download_csv():
    if not session.get("instructor_logged_in"):
        return redirect(url_for("instructor"))
    if not os.path.exists(CSV_FILE):
        save_student("SAMPLE", "Sample Student", "5/5", datetime.now().strftime("%Y-%m-%d %H:%M"))
    return send_file(CSV_FILE, as_attachment=True, download_name="NCoET_Certified_Students.csv")

@app.route("/logout")
def logout():
    session.pop("instructor_logged_in", None)
    return redirect(url_for("instructor"))

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)