from collections import defaultdict, deque
from datetime import datetime
from email.message import EmailMessage
import os
import re
import secrets
import smtplib
import time
from urllib.parse import urlparse

from flask import Flask, jsonify, redirect, render_template, request, session, url_for

from storage import build_submission_record, get_submission_store

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY") or secrets.token_hex(32)
submission_store = get_submission_store()
IS_AZURE = bool(os.getenv("WEBSITE_SITE_NAME"))
app.config.update(
    MAX_CONTENT_LENGTH=64 * 1024,  # 64 KB cap on request bodies
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=IS_AZURE,
)

# Lightweight in-memory rate limit for contact submissions (5 per 10 minutes per IP)
_SUBMIT_HISTORY = defaultdict(deque)
RATE_LIMIT_MAX = 5
RATE_LIMIT_WINDOW_SEC = 600

VALID_PERSONAS = ("business", "nerds")
ALLOWED_IDEA_TYPES = {"General", "Game", "Application"}
ALLOWED_SERVICES = {
    "",
    "Web & SaaS Engineering",
    "AI & Automation",
    "Tech Consulting",
    "Product Prototype",
    "Other",
}
ALLOWED_TIMELINES = {"", "ASAP", "1–3 months", "3–6 months", "Just exploring"}
ALLOWED_BIZ_BUDGETS = {
    "",
    "Under $5,000",
    "$5,000 – $15,000",
    "$15,000 – $30,000",
    "$30,000+",
}
ALLOWED_GAME_PLATFORMS = {"PC", "Xbox", "PlayStation", "Mobile"}
ALLOWED_APP_PLATFORMS = {"Windows", "Mac", "Linux", "Google Play", "Apple Store"}
CONTROL_CHARS_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")

PROJECT_SECTORS = [
    {
        "id": "school",
        "realm": "School",
        "planet": "Genesis Belt",
        "designation": "VC-01 · Academic Foundations",
        "coords": "14.2° N · 088.7° E",
        "summary": "Core systems, networking, simulation, and game coursework built at UAT and WGU.",
        "projects": [
            {
                "id": "cpp-student-lookup",
                "title": "C++ Student Lookup Tool",
                "status": "Completed",
                "status_key": "completed",
                "stack": "C++ · Data Structures",
                "description": "College tool to look up and manage student records using C++.",
                "moon_label": "01",
                "body_type": "asteroid",
                "image": "images/world_asteroid.jpg",
                "image_alt": "Cratered iron-stone asteroid drifting in deep space",
                "url": "https://github.com/Techsimp68/wgu-assignment",
                "url_label": "View on GitHub",
            },
            {
                "id": "network-scanner",
                "title": "Network Scanner",
                "status": "Completed",
                "status_key": "completed",
                "stack": "Python · Networking",
                "description": "Tool to discover active devices on a local network using Python.",
                "moon_label": "02",
                "body_type": "scanner",
                "image": "images/world_scanner.jpg",
                "image_alt": "Deep-space parabolic radar dish probe emitting scan pings",
            },
            {
                "id": "troubleshooting-assistant",
                "title": "Troubleshooting Assistant",
                "status": "Completed",
                "status_key": "completed",
                "stack": "C# · Diagnostics",
                "description": "Guided computer troubleshooting utility built in C#.",
                "moon_label": "03",
                "body_type": "ring",
                "image": "images/world_ringed.jpg",
                "image_alt": "Golden-amber ringed gas giant planet in deep space",
            },
            {
                "id": "tdrpg",
                "title": "TDRPG",
                "status": "Completed",
                "status_key": "completed",
                "stack": "C# · Game Dev",
                "description": "Top-down RPG built as a C# final project at UAT.",
                "moon_label": "04",
                "body_type": "ring",
                "image": "images/world_ringed.jpg",
                "image_alt": "Golden-amber ringed gas giant planet in deep space",
                "url": "https://github.com/Techsimp68/TDRPG",
                "url_label": "View on GitHub",
            },
            {
                "id": "ms549-simulation",
                "title": "MS549 Graph Simulation",
                "status": "Completed",
                "status_key": "completed",
                "stack": "Python · Graphs · Simulation",
                "description": "Graph-based car and rider routing simulation built in Python for MS549.",
                "moon_label": "05",
                "body_type": "asteroid",
                "image": "images/world_asteroid.jpg",
                "image_alt": "Cratered iron-stone asteroid drifting in deep space",
                "url": "https://github.com/Techsimp68/MS549",
                "url_label": "View on GitHub",
            },
        ],
    },
    {
        "id": "professional",
        "realm": "Professional",
        "planet": "Core World",
        "designation": "VC-02 · Client & SaaS Builds",
        "coords": "00.0° N · 000.0° E",
        "summary": "Production web platforms, enterprise APIs, and SaaS products focused on shipping real value.",
        "projects": [
            {
                "id": "vantacore-website",
                "title": "VantaCore Website",
                "status": "Completed",
                "status_key": "completed",
                "stack": "Flask · HTML/CSS · Azure",
                "description": "This website — forged from the void and deployed on Azure App Service.",
                "moon_label": "06",
                "body_type": "core",
                "image": "images/world_core.jpg",
                "image_alt": "Obsidian and forged-crimson volcanic Core World planet",
                "url": "https://github.com/Techsimp68/UATMS587",
                "url_label": "View on GitHub",
            },
            {
                "id": "copilot-intune-plugin",
                "title": "Copilot Intune Plugin",
                "status": "In Progress",
                "status_key": "progress",
                "stack": ".NET 8 · Microsoft Graph · OpenAPI",
                "description": "Web API enabling natural-language Copilot queries for Intune device inventory, check-ins, and compliance.",
                "moon_label": "07",
                "body_type": "scanner",
                "image": "images/world_scanner.jpg",
                "image_alt": "Deep-space parabolic radar dish probe emitting scan pings",
            },
            {
                "id": "solostack",
                "title": "SoloStack",
                "status": "In Progress",
                "status_key": "progress",
                "stack": "SaaS · Finance",
                "description": "SaaS tool to help solo developers track income, taxes, and salary.",
                "moon_label": "08",
                "body_type": "station_wip",
                "image": "images/station_wip.jpg",
                "image_alt": "Orbital space station under construction with scaffolding and amber welding sparks",
            },
            {
                "id": "forgewell",
                "title": "ForgeWell",
                "status": "Planned",
                "status_key": "planned",
                "stack": "Rust · React Native · ONNX · Local AI",
                "description": "Wellness app concept using local AI/SLM models (with cloud fallback) for workouts, meals, and sleep feedback.",
                "moon_label": "09",
                "body_type": "station_wreck",
                "image": "images/station_wreck.jpg",
                "image_alt": "Shattered derelict space station wreckage drifting in deep space",
            },
        ],
    },
    {
        "id": "hobby",
        "realm": "Hobby",
        "planet": "Nebula Moon",
        "designation": "VC-03 · Late-Night Experiments",
        "coords": "62.8° S · 214.5° W",
        "summary": "Web games, audio apps, AI companions, and late-night builder lab experiments.",
        "projects": [
            {
                "id": "dungeon-after-dark",
                "title": "Dungeon After Dark",
                "status": "In Progress",
                "status_key": "progress",
                "stack": "Web Game · Mobile Dice · Optional AI GM",
                "description": "Anime-fantasy tabletop RPG web game with free token movement, a shared display, phone dice-flick controls, and optional AI game mastering. Launching on its own subdomain.",
                "moon_label": "10",
                "body_type": "station_wip",
                "image": "images/station_wip.jpg",
                "image_alt": "Orbital space station under construction with scaffolding and amber welding sparks",
                "url": "",  # Set to live subdomain URL once deployed (e.g., https://dungeonafterdark.yourdomain.com)
                "url_label": "Launch Game",
                "badge_note": "Subdomain Coming Soon",
            },
            {
                "id": "ai-assistant",
                "title": "AI Assistant",
                "status": "In Progress",
                "status_key": "progress",
                "stack": "Python · Voice · Local AI",
                "description": "Offline-first AI assistant with emotion, voice, and task support.",
                "moon_label": "11",
                "body_type": "station_wip",
                "image": "images/station_wip.jpg",
                "image_alt": "Orbital space station under construction with scaffolding and amber welding sparks",
            },
            {
                "id": "bookshelf",
                "title": "bookShelf",
                "status": "Completed",
                "status_key": "completed",
                "stack": "JavaScript · HTML · Audio",
                "description": "Lightweight web audiobook library and player.",
                "moon_label": "12",
                "body_type": "core",
                "image": "images/world_core.jpg",
                "image_alt": "Obsidian and forged-crimson volcanic Core World planet",
                "url": "https://github.com/Techsimp68/bookShelf",
                "url_label": "View on GitHub",
            },
            {
                "id": "snake-cpp",
                "title": "Snake (C++)",
                "status": "Completed",
                "status_key": "completed",
                "stack": "C++ · Console Game",
                "description": "Classic Snake game written in C++.",
                "moon_label": "13",
                "body_type": "rust",
                "image": "images/world_rust.jpg",
                "image_alt": "Oxidized rust-iron and slate alien planet with thin cyan clouds",
                "url": "https://github.com/Techsimp68/Snake",
                "url_label": "View on GitHub",
            },
        ],
    },
]


def _normalize_persona(value):
    if not value:
        return ""
    val = str(value).strip().lower()
    if val in ("nerd", "nerds"):
        return "nerds"
    if val in ("business", "biz", "client"):
        return "business"
    return ""


def get_active_persona(explicit_override=None):
    override = _normalize_persona(explicit_override or request.args.get("persona") or request.args.get("mode"))
    if override in VALID_PERSONAS:
        session["persona"] = override
        return override
    saved = _normalize_persona(session.get("persona"))
    if saved in VALID_PERSONAS:
        return saved
    return "business"


@app.context_processor
def inject_globals():
    saved = _normalize_persona(session.get("persona"))
    return {
        "current_year": datetime.now().year,
        "persona": saved if saved in VALID_PERSONAS else "",
    }


@app.route("/")
@app.route("/landing")
def landing():
    """Dedicated entry gate where visitors choose their purpose."""
    return render_template("landing.html")


@app.route("/enter/<persona>")
def enter_persona(persona):
    chosen = _normalize_persona(persona)
    if chosen not in VALID_PERSONAS:
        return redirect(url_for("landing"))
    session["persona"] = chosen
    next_page = request.args.get("next", "")
    if next_page in ("home", "business", "nerds", "get_projects", "contact"):
        return redirect(url_for(next_page))
    return redirect(url_for("home"))


@app.route("/home")
@app.route("/index")
def home():
    """Actual persona-aware Home screen."""
    persona = get_active_persona()
    if persona == "nerds":
        return render_template("home_nerds.html", persona="nerds")
    return render_template("home_business.html", persona="business")


@app.route("/business")
@app.route("/services")
def business():
    session["persona"] = "business"
    return render_template("business.html", persona="business")


@app.route("/Services")
def services_legacy():
    return redirect(url_for("business"), code=301)


@app.route("/nerds")
@app.route("/about")
def nerds():
    session["persona"] = "nerds"
    return render_template("nerds.html", persona="nerds")


@app.route("/projects")
def get_projects():
    persona = get_active_persona()
    show_all = request.args.get("view", "").strip().lower() == "all"
    if persona == "business" and not show_all:
        visible_sectors = [s for s in PROJECT_SECTORS if s["id"] in ("professional", "school")]
    else:
        visible_sectors = PROJECT_SECTORS
    return render_template(
        "projects.html",
        sectors=visible_sectors,
        persona=persona,
        show_all=show_all,
    )


def _find_project(project_id):
    if not project_id:
        return None
    target = str(project_id).strip().lower()
    for sector in PROJECT_SECTORS:
        for project in sector["projects"]:
            if project["id"].lower() == target:
                return {**project, "realm": sector["realm"], "realm_id": sector["id"]}
    return None


@app.route("/contact")
def contact():
    persona = get_active_persona()
    mode = "nerd" if persona == "nerds" else "business"
    selected_project = _find_project(request.args.get("project"))
    return render_template("contact.html", mode=mode, persona=persona, selected_project=selected_project)


@app.after_request
def apply_security_headers(response):
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
    response.headers.setdefault(
        "Content-Security-Policy",
        "default-src 'self'; "
        "script-src 'self'; "
        "style-src 'self' 'unsafe-inline'; "
        "img-src 'self' data:; "
        "connect-src 'self'; "
        "object-src 'none'; "
        "base-uri 'self'; "
        "form-action 'self'; "
        "frame-ancestors 'none'",
    )
    if IS_AZURE:
        response.headers.setdefault(
            "Strict-Transport-Security",
            "max-age=31536000; includeSubDomains",
        )
    return response


def _clean_text(value, max_len=2000):
    if value is None:
        return ""
    cleaned = CONTROL_CHARS_RE.sub("", str(value))
    return cleaned.strip()[:max_len]


def _clean_header(value, max_len=120):
    return _clean_text(value, max_len).replace("\r", " ").replace("\n", " ")


def _format_list(values, allowlist=None):
    if not isinstance(values, list):
        return ""
    cleaned = []
    for item in values:
        text = _clean_text(item, 80)
        if text and (allowlist is None or text in allowlist):
            cleaned.append(text)
    return ", ".join(dict.fromkeys(cleaned))


def _is_rate_limited(ip_addr):
    now = time.monotonic()
    bucket = _SUBMIT_HISTORY[ip_addr or "unknown"]
    while bucket and (now - bucket[0]) > RATE_LIMIT_WINDOW_SEC:
        bucket.popleft()
    if len(bucket) >= RATE_LIMIT_MAX:
        return True
    bucket.append(now)
    return False


def _is_same_origin():
    origin = request.headers.get("Origin")
    if not origin:
        return True
    parsed_origin = urlparse(origin)
    return parsed_origin.netloc == request.host


EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


@app.route("/submit-contact", methods=["POST"])
def submit_contact():
    if not _is_same_origin():
        return jsonify({
            "success": False,
            "error": "Cross-origin submissions are not permitted.",
        }), 403

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({
            "success": False,
            "error": "Could not read your message. Please refresh and try again.",
        })

    # Honeypot anti-spam trap: silently accept bot submissions without emailing
    if _clean_text(data.get("website"), 200):
        return jsonify({
            "success": True,
            "summary": {"name": "friend", "form_type": "message", "topic": "", "email": ""},
        })

    client_ip = (request.headers.get("X-Forwarded-For") or request.remote_addr or "unknown").split(",")[0].strip()
    if _is_rate_limited(client_ip):
        return jsonify({
            "success": False,
            "error": "Too many messages sent recently. Please wait a few minutes and try again.",
        }), 429

    name = _clean_header(data.get("name"), 120)
    email = _clean_header(data.get("email"), 180)
    message = _clean_text(data.get("message"), 4000)

    field_errors = {}
    if len(name) < 2:
        field_errors["name"] = "Please enter your name or handle (at least 2 characters)."
    if not EMAIL_RE.match(email):
        field_errors["email"] = "Please enter a valid email address."
    if len(message) < 10:
        field_errors["message"] = "Please share a quick message (at least 10 characters)."

    if field_errors:
        return jsonify({
            "success": False,
            "field_errors": field_errors,
            "error": "Please check the highlighted fields before sending.",
        })

    raw_audience = _clean_header(data.get("audience"), 40).lower()
    audience = raw_audience if raw_audience in ("business", "nerd") else "business"
    project_ref = _find_project(data.get("project"))

    lines = [
        f"From: {name}",
        f"Email: {email}",
        f"Form Type: {audience.title()}",
    ]
    if project_ref:
        lines.append(f"Project: {project_ref['title']} ({project_ref['status']} · {project_ref['stack']})")

    # Business-specific fields (allowlisted)
    company = _clean_text(data.get("company"), 160)
    service_needed = _clean_header(data.get("service_needed"), 120)
    if service_needed not in ALLOWED_SERVICES:
        service_needed = ""
    biz_timeline = _clean_header(data.get("biz_timeline"), 80)
    if biz_timeline not in ALLOWED_TIMELINES:
        biz_timeline = ""
    biz_budget = _clean_header(data.get("biz_budget"), 80)
    if biz_budget not in ALLOWED_BIZ_BUDGETS:
        biz_budget = ""
    if audience == "business":
        biz_details = []
        if company:
            biz_details.append(f"Company / Team: {company}")
        if service_needed:
            biz_details.append(f"Service Needed: {service_needed}")
        if biz_timeline:
            biz_details.append(f"Timeline: {biz_timeline}")
        if biz_budget:
            biz_details.append(f"Budget: {biz_budget}")
        if biz_details:
            lines.extend(["", "--- Business Inquiry Details ---", *biz_details])

    lines.extend(["", "Message:", message])

    # Fellow Nerds / Idea Lab fields (allowlisted)
    raw_idea_type = _clean_header(data.get("idea_type"), 40)
    idea_type = raw_idea_type if raw_idea_type in ALLOWED_IDEA_TYPES else "General"
    engagement_type = _clean_header(data.get("engagement_type"), 40)
    ENGAGEMENT_LABELS = {
        "paid_build": "Paid Build-Out (Hire VantaCore; submitter retains project ownership under contract)",
        "concept_handoff": "Passion Project Concept Handoff (grants VantaCore right to build, publish, and sell as their own)",
    }

    if idea_type in ("Game", "Application") and engagement_type not in ENGAGEMENT_LABELS:
        return jsonify({
            "success": False,
            "field_errors": {
                "engagement": "Please pick either Paid Build-Out or Passion Project Concept Handoff.",
            },
            "error": "Please select how you'd like VantaCore to handle this idea.",
        })

    # Persist normalized record BEFORE emailing (no-op when DB_BACKEND=none)
    platforms_value = ""
    timeframe_value = ""
    budget_value = biz_budget
    problem_value = ""
    details_value = ""

    if idea_type and idea_type != "General":
        lines.extend(["", f"--- Idea Lab Submission ({idea_type}) ---"])
        if engagement_type in ENGAGEMENT_LABELS:
            lines.append(f"Collaboration / Ownership: {ENGAGEMENT_LABELS[engagement_type]}")
        if idea_type == "Game":
            platforms_value = _format_list(data.get("game_platforms"), ALLOWED_GAME_PLATFORMS)
            timeframe_value = _clean_text(data.get("game_timeframe"), 160)
            budget_value = _clean_text(data.get("game_budget"), 120)
            details_value = _clean_text(data.get("game_idea"), 3000)
            if platforms_value:
                lines.append(f"Platforms: {platforms_value}")
            if timeframe_value:
                lines.append(f"Timeframe: {timeframe_value}")
            if budget_value:
                lines.append(f"Budget: {budget_value}")
            if details_value:
                lines.extend(["", "Game Idea:", details_value])
        elif idea_type == "Application":
            platforms_value = _format_list(data.get("app_platforms"), ALLOWED_APP_PLATFORMS)
            problem_value = _clean_text(data.get("app_problem"), 2000)
            budget_value = _clean_text(data.get("app_budget"), 120)
            details_value = _clean_text(data.get("app_details"), 3000)
            if platforms_value:
                lines.append(f"Target Platforms: {platforms_value}")
            if budget_value:
                lines.append(f"Budget: {budget_value}")
            if problem_value:
                lines.extend(["", "Problem Solved:", problem_value])
            if details_value:
                lines.extend(["", "Application Details:", details_value])

    record = build_submission_record(
        audience=audience,
        name=name,
        email=email,
        message=message,
        project_ref=project_ref,
        company=company,
        service_needed=service_needed,
        biz_timeline=biz_timeline,
        biz_budget=biz_budget,
        idea_type=idea_type,
        engagement_type=engagement_type,
        platforms=platforms_value,
        timeframe=timeframe_value,
        budget=budget_value,
        problem=problem_value,
        details=details_value,
        client_ip=client_ip,
        secret_salt=str(app.secret_key),
    )

    stored = False
    try:
        stored = submission_store.save(record)
    except Exception:
        app.logger.exception("Failed to persist submission to %s", submission_store.backend_name)

    subject = f"New Contact from {name}"
    if project_ref:
        subject = f"[{project_ref['title']}] {subject}"
    elif audience == "business" and service_needed:
        subject = f"[Business · {service_needed}] {subject}"
    elif audience == "nerd" and idea_type:
        subject = f"[Idea Lab · {idea_type}] {subject}"
    else:
        subject = f"[{audience.title()}] {subject}"

    body = "\n".join(lines)

    try:
        send_email(subject, body, reply_to=email)
        return jsonify({
            "success": True,
            "stored": stored,
            "summary": {
                "name": name,
                "email": email,
                "form_type": "Business Inquiry" if audience == "business" else "Idea Lab",
                "topic": project_ref["title"] if project_ref else (service_needed or idea_type or "General"),
            },
        })
    except RuntimeError as exc:
        app.logger.error("Email configuration error: %s", exc)
        if stored:
            return jsonify({
                "success": True,
                "stored": True,
                "summary": {
                    "name": name,
                    "email": email,
                    "form_type": "Business Inquiry" if audience == "business" else "Idea Lab",
                    "topic": project_ref["title"] if project_ref else (service_needed or idea_type or "General"),
                },
            })
        return jsonify({
            "success": False,
            "error": "Email delivery isn't configured on this environment yet. (SMTP settings missing.)",
        }), 503
    except Exception:
        app.logger.exception("Failed to send contact email")
        if stored:
            return jsonify({
                "success": True,
                "stored": True,
                "summary": {
                    "name": name,
                    "email": email,
                    "form_type": "Business Inquiry" if audience == "business" else "Idea Lab",
                    "topic": project_ref["title"] if project_ref else (service_needed or idea_type or "General"),
                },
            })
        return jsonify({
            "success": False,
            "error": "Unable to send your message right now. Please try again in a moment.",
        }), 500


def send_email(subject, body, reply_to=None):
    smtp_user = os.getenv("SMTP_USER")
    smtp_pass = os.getenv("SMTP_PASS")
    smtp_server = os.getenv("SMTP_SERVER", "smtp.zoho.com")
    smtp_port = int(os.getenv("SMTP_PORT", 587))

    if not smtp_user or not smtp_pass:
        raise RuntimeError("SMTP_USER or SMTP_PASS environment variable is missing")

    msg = EmailMessage()
    msg["Subject"] = _clean_header(subject, 200)
    msg["From"] = smtp_user
    msg["To"] = smtp_user
    if reply_to:
        msg["Reply-To"] = _clean_header(reply_to, 180)
    msg.set_content(body)

    with smtplib.SMTP(smtp_server, smtp_port) as server:
        server.starttls()
        server.login(smtp_user, smtp_pass)
        server.send_message(msg)


@app.route("/health")
def health_check():
    return jsonify({"status": "ok"}), 200


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(debug=False, host="0.0.0.0", port=port)
