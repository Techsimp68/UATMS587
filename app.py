from datetime import datetime, timezone
from email.message import EmailMessage
import os
import re
import smtplib

from flask import Flask, render_template, request, jsonify
from catalog import BUSINESS_SERVICES, NERD_INTERESTS, projects_for

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 32 * 1024


@app.context_processor
def inject_year():
    return {"current_year": datetime.now(timezone.utc).year}


@app.route("/")
@app.route("/index")
def home():
    return render_template("index.html")


@app.route("/business")
def business():
    return render_template("business.html", audience="business",
                           services=BUSINESS_SERVICES, projects=projects_for("business"))


@app.route("/nerd")
def nerd():
    return render_template("nerd.html", audience="nerd",
                           interests=NERD_INTERESTS, projects=projects_for("nerd"))


@app.route("/contact")
def contact():
    requested_audience = request.args.get("audience")
    audience = requested_audience if requested_audience in ("business", "nerd") else None
    return render_template("contact.html", audience=audience)


@app.route("/about")
def about():
    return render_template("about.html")


@app.route("/Services")
def services():
    return render_template("Services.html")


@app.route("/projects")
def get_projects():
    return render_template("projects.html")


@app.route("/submit-contact", methods=["POST"])
def submit_contact():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Invalid request"}), 400

    # Basic bot trap: successful-looking response, without sending an email.
    if data.get("website"):
        return jsonify({"success": True})

    fields = ("name", "email", "message")
    if any(not isinstance(data.get(key), str) for key in fields):
        return jsonify({"error": "Please complete all required fields."}), 400
    name, email, message = (data[key].strip() for key in fields)

    if not 1 <= len(name) <= 100 or "\n" in name or "\r" in name:
        return jsonify({"error": "Enter a valid name (1-100 characters)."}), 400
    if len(email) > 254 or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        return jsonify({"error": "Enter a valid email address."}), 400
    if not 1 <= len(message) <= 5000:
        return jsonify({"error": "Message must be between 1 and 5000 characters."}), 400

    details = []
    if data.get('audience') in ('business', 'nerd'):
        details.append(f"Site audience: {data['audience']}")
    for key, label in [
        ("idea_type", "Idea type"),
        ("game_platforms", "Game platforms"),
        ("game_timeframe", "Game timeframe"),
        ("game_budget", "Game budget"),
        ("game_idea", "Game idea"),
        ("app_platforms", "Application platforms"),
        ("app_problem", "Problem to solve"),
        ("app_budget", "Application budget"),
        ("app_details", "Application details"),
    ]:
        value = data.get(key)
        if isinstance(value, list):
            value = ", ".join(str(item)[:100] for item in value[:12])
        if isinstance(value, str) and value.strip():
            details.append(f"{label}: {value.strip()[:3000]}")

    subject = f"New Contact from {name}"
    body = f"From: {name}\nEmail: {email}\n\nMessage:\n{message}"
    if details:
        body += "\n\nProject inquiry:\n" + "\n".join(details)

    try:
        send_email(subject, body, reply_to=email)
        return jsonify({"success": True})
    except Exception:
        app.logger.exception("Contact form email could not be delivered")
        return jsonify({"error": "Message could not be sent. Please try again later."}), 503


def send_email(subject, body, reply_to=None):
    smtp_user = os.getenv("SMTP_USER")
    smtp_pass = os.getenv("SMTP_PASS")
    smtp_server = os.getenv("SMTP_SERVER", "smtp.zoho.com")
    smtp_port = int(os.getenv("SMTP_PORT", 587))
    if not smtp_user or not smtp_pass:
        raise RuntimeError("SMTP credentials are not configured")

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = smtp_user
    msg["To"] = smtp_user
    if reply_to:
        msg["Reply-To"] = reply_to
    msg.set_content(body)

    with smtplib.SMTP(smtp_server, smtp_port, timeout=20) as server:
        server.starttls()
        server.login(smtp_user, smtp_pass)
        server.send_message(msg)


@app.route("/health")
def health_check():
    return jsonify({"status": "ok"}), 200


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(debug=False, host="0.0.0.0", port=port)
