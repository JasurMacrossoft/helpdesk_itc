# ── Telegram Groups Page ─────────────────────────────────────────────────────
"""
Admin GUI — Flask application
Connects to the FastAPI backend via HTTP.
"""
from flask import (
    Flask, render_template, redirect, url_for,
    session, request, flash, jsonify
)
from functools import wraps
import httpx
import os
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "dev-secret")

API = os.getenv("BACKEND_BASE_URL", "http://localhost:8050")


# ── Auth helpers ──────────────────────────────────────────────────────────────

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "token" not in session:
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated


def api_headers():
    return {"Authorization": f"Bearer {session.get('token', '')}"}


def api_get(path, **params):
    try:
        r = httpx.get(f"{API}{path}", headers=api_headers(), params=params, timeout=10)
        r.raise_for_status()
        return r.json()
    except httpx.HTTPStatusError as e:
        if e.response.status_code == 401:
            session.clear()
        return None
    except Exception:
        return None


def api_post(path, json=None):
    try:
        r = httpx.post(f"{API}{path}", headers=api_headers(), json=json, timeout=10)
        r.raise_for_status()
        return r.json()
    except Exception:
        return None


def api_patch(path, json=None):
    try:
        r = httpx.patch(f"{API}{path}", headers=api_headers(), json=json, timeout=10)
        r.raise_for_status()
        return r.json()
    except Exception:
        return None


def api_delete(path):
    try:
        r = httpx.delete(f"{API}{path}", headers=api_headers(), timeout=10)
        r.raise_for_status()
        return True
    except Exception:
        return False


# ── Routes ────────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    if "token" not in session:
        return redirect(url_for("login"))
    return redirect(url_for("dashboard"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        try:
            r = httpx.post(
                f"{API}/api/auth/token",
                data={"username": username, "password": password},
                headers={"Content-Type": "application/x-www-form-urlencoded"},
                timeout=10,
            )
            if r.status_code == 200:
                data = r.json()
                session["token"]     = data["access_token"]
                session["full_name"] = data["full_name"]
                session["role"]      = data["role"]
                session["staff_id"]  = data["staff_id"]
                return redirect(url_for("dashboard"))
            else:
                flash("Invalid username or password", "error")
        except Exception:
            flash("Cannot connect to backend", "error")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/dashboard")
@login_required
def dashboard():
    stats = api_get("/api/tickets/stats") or {}
    tickets = api_get("/api/tickets/", status="open", page_size=10) or {"items": [], "total": 0}
    return render_template("dashboard.html", stats=stats, tickets=tickets["items"])


@app.route("/tickets")
@login_required
def tickets():
    status   = request.args.get("status", "")
    is_name  = request.args.get("is_name", "")
    region   = request.args.get("region", "")
    page     = int(request.args.get("page", 1))
    
    UZ_REGIONS = [
        "Toshkent shahri", "Toshkent viloyati", "Andijon viloyati",
        "Farg'ona viloyati", "Namangan viloyati", "Samarqand viloyati",
        "Buxoro viloyati", "Qashqadaryo viloyati", "Surxondaryo viloyati",
        "Jizzax viloyati", "Sirdaryo viloyati", "Navoiy viloyati",
        "Xorazm viloyati", "Qoraqalpog'iston Respublikasi"
    ]
    
    params = {"page": page, "page_size": 20}
    if status:  params["status"]  = status
    if is_name: params["is_name"] = is_name
    if region:  params["region"]  = region
    
    data = api_get("/api/tickets/", **params) or {"items": [], "total": 0, "page": page, "page_size": 20}
    return render_template("tickets.html", data=data, status=status, is_name=is_name, region=region, page=page, regions=UZ_REGIONS)


@app.route("/tickets/<ticket_id>")
@login_required
def ticket_detail(ticket_id):
    ticket   = api_get(f"/api/tickets/{ticket_id}")
    messages = api_get(f"/api/tickets/{ticket_id}/messages") or []
    staff    = api_get("/api/staff/") or []
    # Fetch AI solution suggestions
    suggestions = []
    if ticket:
        suggestions = api_get(
            "/api/solutions/search",
            q=ticket.get("description", ""),
            is_name=ticket.get("is_name", ""),
            limit=3
        ) or []
    return render_template(
        "ticket_detail.html",
        ticket=ticket,
        messages=messages,
        staff=staff,
        suggestions=suggestions,
    )


@app.route("/tickets/<ticket_id>/update-status", methods=["POST"])
@login_required
def update_status(ticket_id):
    status      = request.form.get("status")
    assigned_to = request.form.get("assigned_to") or None
    result = api_patch(f"/api/tickets/{ticket_id}/status",
                       json={"status": status, "assigned_to": assigned_to})
    if result:
        flash(f"Status updated to {status}", "success")
        # If resolved, send notification to user via backend
        if status == "resolved":
            api_post(f"/api/tickets/{ticket_id}/notify-resolved")
    else:
        flash("Failed to update status", "error")
    return redirect(url_for("ticket_detail", ticket_id=ticket_id))


@app.route("/tickets/<ticket_id>/send-message", methods=["POST"])
@login_required
def send_message(ticket_id):
    body = request.form.get("body", "").strip()
    if not body:
        flash("Message cannot be empty", "error")
        return redirect(url_for("ticket_detail", ticket_id=ticket_id))
    result = api_post(f"/api/tickets/{ticket_id}/messages",
                      json={"body": body, "sender": "agent"})
    if result:
        # Also forward to user via Telegram (backend handles this)
        api_post(f"/api/tickets/{ticket_id}/notify-message", json={"body": body})
    return redirect(url_for("ticket_detail", ticket_id=ticket_id))


@app.route("/tickets/<ticket_id>/save-solution", methods=["POST"])
@login_required
def save_solution(ticket_id):
    solution_text = request.form.get("solution_text", "").strip()
    ticket = api_get(f"/api/tickets/{ticket_id}")
    if not solution_text or not ticket:
        flash("Solution text required", "error")
        return redirect(url_for("ticket_detail", ticket_id=ticket_id))
    api_post("/api/solutions/", json={
        "ticket_id":       ticket_id,
        "is_name":         ticket.get("is_name", ""),
        "problem_summary": ticket.get("description", ""),
        "solution_text":   solution_text,
    })
    flash("Solution saved to knowledge base!", "success")
    return redirect(url_for("ticket_detail", ticket_id=ticket_id))


@app.route("/systems")
@login_required
def systems_page():
    if session.get("role") != "admin":
        flash("Admin only", "error")
        return redirect(url_for("dashboard"))
    systems = api_get("/api/systems/") or []
    return render_template("systems.html", systems=systems)


@app.route("/systems/create", methods=["POST"])
@login_required
def create_system():
    payload = {"name": request.form.get("name")}
    group_id = request.form.get("group_id")
    if group_id and group_id.strip():
        try:
            payload["group_id"] = int(group_id)
        except Exception:
            flash("Group ID must be a number", "error")
            return redirect(url_for("systems_page"))
    result = api_post("/api/systems/", json=payload)
    if result:
        flash("System created", "success")
    else:
        flash("Failed to create system", "error")
    return redirect(url_for("systems_page"))


@app.route("/systems/<system_id>/update", methods=["POST"])
@login_required
def update_system(system_id):
    payload = {"name": request.form.get("name")}
    group_id = request.form.get("group_id")
    if group_id and group_id.strip():
        try:
            payload["group_id"] = int(group_id)
        except Exception:
            flash("Group ID must be a number", "error")
            return redirect(url_for("systems_page"))
    result = api_patch(f"/api/systems/{system_id}", json=payload)
    if result:
        flash("System updated", "success")
    else:
        flash("Failed to update system", "error")
    return redirect(url_for("systems_page"))


@app.route("/systems/<system_id>/delete", methods=["POST"])
@login_required
def delete_system(system_id):
    result = api_delete(f"/api/systems/{system_id}")
    if result:
        flash("System deleted", "success")
    else:
        flash("Failed to delete system", "error")
    return redirect(url_for("systems_page"))


@app.route("/staff")
@login_required
def staff_page():
    if session.get("role") != "admin":
        flash("Admin only", "error")
        return redirect(url_for("dashboard"))
        
    UZ_REGIONS = [
        "Toshkent shahri", "Toshkent viloyati", "Andijon viloyati",
        "Farg'ona viloyati", "Namangan viloyati", "Samarqand viloyati",
        "Buxoro viloyati", "Qashqadaryo viloyati", "Surxondaryo viloyati",
        "Jizzax viloyati", "Sirdaryo viloyati", "Navoiy viloyati",
        "Xorazm viloyati", "Qoraqalpog'iston Respublikasi"
    ]
        
    staff = api_get("/api/staff/") or []
    systems = api_get("/api/systems/") or []
    return render_template("staff.html", staff=staff, systems=systems, regions=UZ_REGIONS)


@app.route("/staff/create", methods=["POST"])
@login_required
def create_staff():
    payload = {
        "username":  request.form.get("username"),
        "password":  request.form.get("password"),
        "full_name": request.form.get("full_name"),
        "role":      request.form.get("role", "agent"),
        "system_ids": request.form.getlist("system_ids"),
        "regions": request.form.getlist("regions"),
    }
    tg_user_id = request.form.get("tg_user_id")
    if tg_user_id and tg_user_id.strip():
        try:
            payload["tg_user_id"] = int(tg_user_id)
        except ValueError:
            flash("Telegram User ID must be a number", "error")
            return redirect(url_for("staff_page"))
    tg_username = request.form.get("tg_username")
    if tg_username and tg_username.strip():
        payload["tg_username"] = tg_username.strip().lstrip("@")

    result = api_post("/api/staff/", json=payload)
    if result:
        flash("Staff member created", "success")
    else:
        flash("Failed to create staff member", "error")
    return redirect(url_for("staff_page"))


@app.route("/staff/<staff_id>/update", methods=["POST"])
@login_required
def update_staff(staff_id):
    payload = {
        "full_name": request.form.get("full_name"),
        "role":      request.form.get("role"),
        "is_active": request.form.get("is_active") == "true",
        "system_ids": request.form.getlist("system_ids"),
        "regions": request.form.getlist("regions"),
    }
    password = request.form.get("password", "").strip()
    if password:
        payload["password"] = password
    tg_user_id = request.form.get("tg_user_id", "").strip()
    if tg_user_id:
        try:
            payload["tg_user_id"] = int(tg_user_id)
        except ValueError:
            flash("Telegram User ID must be a number", "error")
            return redirect(url_for("staff_page"))
    tg_username = request.form.get("tg_username", "").strip()
    if tg_username:
        payload["tg_username"] = tg_username.lstrip("@")

    result = api_patch(f"/api/staff/{staff_id}", json=payload)
    if result:
        flash("Staff member updated", "success")
    else:
        flash("Failed to update staff member", "error")
    return redirect(url_for("staff_page"))


@app.route("/groups")
@login_required
def groups_page():
    groups = api_get("/api/group-messages/groups") or []
    group_id = request.args.get("group_id")
    messages = []
    if group_id:
        messages = api_get(f"/api/group-messages/by-group/{group_id}") or []
    return render_template("groups.html", groups=groups, messages=messages, selected_group=group_id)


if __name__ == "__main__":
    host = os.getenv("ADMIN_HOST", "0.0.0.0")
    port = int(os.getenv("ADMIN_PORT", 5000))
    app.run(host=host, port=port, debug=False)
