import os
import re
import sys
import io
import time
import secrets
from datetime import datetime, timezone, timedelta
from functools import wraps
from pathlib import Path
from flask import Flask, request, jsonify, render_template, send_from_directory, redirect, url_for, session, flash
from flask_cors import CORS
from PIL import Image
from werkzeug.security import generate_password_hash, check_password_hash

# Ensure project root is in path
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src import config
from src.predictor import get_predictor
from database.db import (
    init_db, get_plant_info, get_all_plants, get_plant_by_id, get_plant_by_slug,
    get_related_plants, get_all_categories, get_user_by_id, get_user_by_email_or_username,
    create_user, update_user_profile, update_user_password, get_all_users,
    update_user_status, delete_user, get_user_favorites, is_plant_favorite,
    add_user_favorite, remove_user_favorite, log_identification, get_user_history,
    get_all_identifications, add_feedback, get_all_feedback, update_feedback_status,
    get_admin_analytics_data, get_all_system_settings, update_system_setting,
    create_plant, update_plant, delete_plant,
    create_password_reset_token, verify_and_consume_reset_token
)

app = Flask(
    __name__,
    template_folder=str(ROOT_DIR / "api" / "templates"),
    static_folder=str(ROOT_DIR / "api" / "static")
)
app.secret_key = os.environ.get("SECRET_KEY", "ayurleaf-production-secret-key-2026-medicinal-plant-identification")
app.config["TEMPLATES_AUTO_RELOAD"] = True
CORS(app)

# Initialize database tables & seed 50 plants data
init_db()

# Pre-warm & load model ONCE at server startup
print("[Startup] Initializing AyurLeaf Predictor...")
predictor = None
try:
    predictor = get_predictor()
    print("[Startup] Model successfully loaded and ready for predictions.")
except Exception as e:
    print(f"[Startup Warning] Model could not be loaded on startup ({e}). Train a model first.")

# -------------------------------------------------------------
# Authentication & Authorization Helpers
# -------------------------------------------------------------

def get_current_user():
    user_id = session.get("user_id")
    if not user_id:
        return None
    return get_user_by_id(user_id)

@app.context_processor
def inject_globals():
    return {
        "current_user": get_current_user(),
        "total_species_count": 50,
        "ai_model_classes_count": len(config.CLASSES),
        "app_version": "2.4.0",
        "system_settings": get_all_system_settings()
    }

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get("user_id"):
            if request.is_json or request.path.startswith("/api/"):
                return jsonify({"success": False, "error": "Authentication required"}), 401
            return redirect(url_for("login_page", next=request.path))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        user_id = session.get("user_id")
        if not user_id or session.get("role") != "admin":
            if request.is_json or request.path.startswith("/api/"):
                return jsonify({"success": False, "error": "Admin privileges required"}), 403
            return redirect(url_for("login_page", error="Admin privileges required to access that area."))
        return f(*args, **kwargs)
    return decorated_function

# -------------------------------------------------------------
# Web Page Routes (HTML)
# -------------------------------------------------------------

@app.route("/")
def home():
    """Discover Medicinal Plants - Landing Page."""
    featured_plants = get_all_plants()[:6]
    categories = get_all_categories()
    stats = get_admin_analytics_data()
    return render_template(
        "index.html",
        featured_plants=featured_plants,
        categories=categories,
        stats=stats,
        classes=config.CLASSES,
        threshold=config.CONFIDENCE_THRESHOLD
    )

@app.route("/identify")
def identify_page():
    """Interactive Plant Identification Studio."""
    all_plants = get_all_plants()
    return render_template(
        "identify.html",
        classes=config.CLASSES,
        threshold=config.CONFIDENCE_THRESHOLD,
        plants=all_plants
    )

@app.route("/plants")
def plants_page():
    """Browse All 50 Curated Medicinal Plants with Search & Filters."""
    category = request.args.get("category", "")
    search = request.args.get("search", "")
    sort = request.args.get("sort", "asc")
    plants = get_all_plants(category=category, search=search, sort=sort)
    categories = get_all_categories()
    user_id = session.get("user_id")
    favorites_set = set()
    if user_id:
        favs = get_user_favorites(user_id)
        favorites_set = {f["id"] for f in favs}

    return render_template(
        "plants.html",
        plants=plants,
        categories=categories,
        active_category=category,
        search_query=search,
        sort_order=sort,
        favorites_set=favorites_set
    )

@app.route("/plant/<id_or_slug>")
def plant_details_page(id_or_slug):
    """Plant Details Page with High-Resolution Gallery & Ayurvedic Profile."""
    plant = None
    if id_or_slug.isdigit():
        plant = get_plant_by_id(int(id_or_slug))
    if not plant:
        plant = get_plant_by_slug(id_or_slug)
    if not plant:
        flash("Plant species not found in database.", "error")
        return redirect(url_for("plants_page"))

    user_id = session.get("user_id")
    is_fav = is_plant_favorite(user_id, plant["id"]) if user_id else False
    related = get_related_plants(plant["id"], plant["category"], limit=3)

    return render_template(
        "plant_details.html",
        plant=plant,
        is_favorite=is_fav,
        related_plants=related
    )

@app.route("/compare")
def compare_page():
    """Interactive Plant Comparison Tool."""
    all_plants = get_all_plants()
    p1_id = request.args.get("p1")
    p2_id = request.args.get("p2")
    plant1 = None
    plant2 = None
    if p1_id and p1_id.isdigit():
        plant1 = get_plant_by_id(int(p1_id))
    if p2_id and p2_id.isdigit():
        plant2 = get_plant_by_id(int(p2_id))
    if not plant1 and all_plants:
        plant1 = all_plants[0]
    if not plant2 and len(all_plants) > 1:
        plant2 = all_plants[1]

    return render_template(
        "compare.html",
        plants=all_plants,
        plant1=plant1,
        plant2=plant2
    )

@app.route("/education")
@app.route("/learn")
def learn_page():
    """Curated Educational Section."""
    return render_template("learn.html")

@app.route("/login")
def login_page():
    """Modern User & Admin Login."""
    if session.get("user_id"):
        if session.get("role") == "admin":
            return redirect(url_for("admin_dashboard_page"))
        return redirect(url_for("dashboard_page"))
    return render_template("login.html")

@app.route("/register")
def register_page():
    """User Registration."""
    if session.get("user_id"):
        return redirect(url_for("dashboard_page"))
    return render_template("register.html")

@app.route("/forgot-password")
def forgot_password_page():
    """Forgot & Reset Password Page."""
    if session.get("user_id"):
        return redirect(url_for("dashboard_page"))
    return render_template("forgot_password.html")

@app.route("/logout")
def logout():
    """Secure Session Logout."""
    session.clear()
    flash("You have been securely logged out.", "info")
    return redirect(url_for("login_page"))

@app.route("/dashboard")
@login_required
def dashboard_page():
    """User Dashboard with Quick Actions and Activity."""
    user = get_current_user()
    favs = get_user_favorites(user["id"])
    history = get_user_history(user["id"], limit=6)
    all_plants = get_all_plants()

    return render_template(
        "dashboard.html",
        user=user,
        favorites=favs,
        recent_history=history,
        total_plants=len(all_plants)
    )

@app.route("/favorites")
@app.route("/my-favorites")
@login_required
def favorites_page():
    """My Favorite Plants Page."""
    user = get_current_user()
    favs = get_user_favorites(user["id"])
    return render_template("favorites.html", favorites=favs)

@app.route("/history")
@login_required
def history_page():
    """User's Identification History."""
    user = get_current_user()
    history = get_user_history(user["id"], limit=100)
    return render_template("history.html", history=history)

@app.route("/profile")
@login_required
def profile_page():
    """User Profile and Account Management."""
    user = get_current_user()
    favs = get_user_favorites(user["id"])
    history = get_user_history(user["id"], limit=5)
    return render_template("profile.html", user=user, favorites_count=len(favs), history_count=len(history))

# -------------------------------------------------------------
# Admin Area Pages
# -------------------------------------------------------------

@app.route("/admin")
@app.route("/admin/dashboard")
@admin_required
def admin_dashboard_page():
    """Admin Dashboard with Key System Metrics & Charts."""
    analytics = get_admin_analytics_data()
    recent_identifications = get_all_identifications(limit=8)
    recent_feedback = get_all_feedback()[:6]
    return render_template(
        "admin_dashboard.html",
        analytics=analytics,
        recent_identifications=recent_identifications,
        recent_feedback=recent_feedback
    )

@app.route("/admin/plants")
@admin_required
def admin_plants_page():
    """Admin Plant Management (CRUD)."""
    plants = get_all_plants()
    categories = get_all_categories()
    return render_template("admin_plants.html", plants=plants, categories=categories, ai_classes=config.CLASSES)

@app.route("/admin/images")
@app.route("/admin/dataset")
def admin_images_page():
    """Admin Image & Dataset Management."""
    if not session.get("user_id") or session.get("role") != "admin":
        return redirect(url_for("login_page", error="Admin privileges required."))
    plants = get_all_plants()
    return render_template("admin_images.html", plants=plants, ai_classes=config.CLASSES)

@app.route("/admin/users")
@admin_required
def admin_users_page():
    """Admin User Management."""
    users = get_all_users()
    return render_template("admin_users.html", users=users)

@app.route("/admin/identifications")
@admin_required
def admin_identifications_page():
    """Admin Identification Monitoring."""
    plant_filter = request.args.get("plant", "")
    user_filter = request.args.get("user", "")
    identifications = get_all_identifications(limit=150, plant_filter=plant_filter, user_filter=user_filter)
    return render_template(
        "admin_identifications.html",
        identifications=identifications,
        plant_filter=plant_filter,
        user_filter=user_filter
    )

@app.route("/admin/feedback")
@admin_required
def admin_feedback_page():
    """Admin Feedback Review."""
    feedback = get_all_feedback()
    return render_template("admin_feedback.html", feedback=feedback)

@app.route("/admin/analytics")
@admin_required
def admin_analytics_page():
    """Admin Deep Analytics."""
    analytics = get_admin_analytics_data()
    return render_template("admin_analytics.html", analytics=analytics)

@app.route("/admin/settings")
@admin_required
def admin_settings_page():
    """Admin System Settings."""
    settings = get_all_system_settings()
    return render_template("admin_settings.html", settings=settings)

# -------------------------------------------------------------
# Authentication REST API
# -------------------------------------------------------------

@app.route("/api/auth/register", methods=["POST"])
def api_register():
    data = request.get_json() or request.form
    full_name = data.get("full_name", "").strip()
    email = data.get("email", "").strip().lower()
    username = data.get("username", "").strip().lower()
    password = data.get("password", "")
    confirm_password = data.get("confirm_password", "")

    if not full_name or not email or not username or not password:
        return jsonify({"success": False, "error": "All fields are required."}), 400

    if "@" not in email or "." not in email:
        return jsonify({"success": False, "error": "Please provide a valid email address."}), 400

    if len(password) < 6:
        return jsonify({"success": False, "error": "Password must be at least 6 characters long."}), 400

    if password != confirm_password:
        return jsonify({"success": False, "error": "Passwords do not match."}), 400

    # Prevent duplicate email / username
    if get_user_by_email_or_username(email):
        return jsonify({"success": False, "error": "Email is already registered. Please login."}), 409
    if get_user_by_email_or_username(username):
        return jsonify({"success": False, "error": "Username is already taken. Please choose another."}), 409

    pw_hash = generate_password_hash(password)
    user_id = create_user(username, email, full_name, pw_hash, role="user")

    # Set session
    session["user_id"] = user_id
    session["username"] = username
    session["role"] = "user"

    return jsonify({
        "success": True,
        "message": "Registration successful! Welcome to AyurLeaf.",
        "redirect_url": url_for("dashboard_page"),
        "user": {"id": user_id, "username": username, "email": email, "full_name": full_name, "role": "user"}
    }), 201

EMAIL_REGEX = re.compile(r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$")
USERNAME_REGEX = re.compile(r"^[a-zA-Z0-9_.-]{3,80}$")


def validate_auth_identifier(raw_identifier: str):
    """Validate email or username identifier format for login and password reset."""
    identifier = (raw_identifier or "").strip().lower()
    if not identifier:
        return None, "Email address or username is required."
    if any(ch.isspace() for ch in identifier):
        return None, "Email or username cannot contain spaces."
    if "@" in identifier:
        if not EMAIL_REGEX.match(identifier):
            return None, "Please enter a valid email address (e.g. name@domain.com)."
    elif not USERNAME_REGEX.match(identifier):
        return None, "Username must be 3–80 characters (letters, numbers, _, ., -)."
    return identifier, None


def mask_email(email: str) -> str:
    """Mask email local-part for safe display during password recovery."""
    if "@" not in (email or ""):
        return "***"
    local, domain = email.split("@", 1)
    prefix = local[:2] if len(local) > 2 else local[:1]
    return f"{prefix}***@{domain}"


@app.route("/api/auth/login", methods=["POST"])
def api_login():
    data = request.get_json(silent=True) or request.form
    raw_identifier = data.get("identifier", "")
    password = data.get("password", "")
    remember = bool(data.get("remember", True))

    field_errors = {}
    identifier, id_err = validate_auth_identifier(raw_identifier)
    if id_err:
        field_errors["identifier"] = id_err

    if not password:
        field_errors["password"] = "Password is required."
    elif len(password) < 6:
        field_errors["password"] = "Password must be at least 6 characters long."

    if field_errors:
        first_err = field_errors.get("identifier") or field_errors.get("password")
        return jsonify({"success": False, "error": first_err, "field_errors": field_errors}), 400

    user = get_user_by_email_or_username(identifier)
    if not user:
        return jsonify({"success": False, "error": "Invalid credentials. Account not found."}), 401

    if user.get("status") == "blocked":
        return jsonify({"success": False, "error": "This account has been deactivated. Please contact administrator."}), 403

    if not check_password_hash(user["password_hash"], password):
        return jsonify({"success": False, "error": "Invalid credentials. Incorrect password."}), 401

    # Successful login
    session.permanent = remember
    session["user_id"] = user["id"]
    session["username"] = user["username"]
    session["role"] = user["role"]

    redirect_url = url_for("admin_dashboard_page") if user["role"] == "admin" else url_for("dashboard_page")
    next_url = request.args.get("next") or request.form.get("next")
    if next_url and next_url.startswith("/"):
        redirect_url = next_url

    return jsonify({
        "success": True,
        "message": f"Welcome back, {user['full_name']}!",
        "redirect_url": redirect_url,
        "user": {
            "id": user["id"],
            "username": user["username"],
            "email": user["email"],
            "full_name": user["full_name"],
            "role": user["role"]
        }
    }), 200


@app.route("/api/auth/forgot-password", methods=["POST"])
def api_forgot_password():
    """Generates a time-limited 6-digit reset code for an active account."""
    data = request.get_json(silent=True) or request.form
    identifier, id_err = validate_auth_identifier(data.get("identifier", ""))
    if id_err:
        return jsonify({"success": False, "error": id_err, "field_errors": {"identifier": id_err}}), 400

    user = get_user_by_email_or_username(identifier)
    if not user:
        return jsonify({
            "success": False,
            "error": "No account found matching that email address or username."
        }), 404

    if user.get("status") == "blocked":
        return jsonify({
            "success": False,
            "error": "This account is deactivated. Please contact the administrator."
        }), 403

    reset_code = f"{secrets.randbelow(900000) + 100000}"
    expires_at = (datetime.now(timezone.utc) + timedelta(minutes=15)).strftime("%Y-%m-%d %H:%M:%S")
    create_password_reset_token(user["id"], reset_code, expires_at)

    return jsonify({
        "success": True,
        "message": f"Verification code generated for {mask_email(user['email'])}. Valid for 15 minutes.",
        "masked_email": mask_email(user["email"]),
        "demo_reset_code": reset_code,
        "expires_in_minutes": 15
    }), 200


@app.route("/api/auth/reset-password", methods=["POST"])
def api_reset_password():
    """Verifies the 6-digit reset code and updates the user's password."""
    data = request.get_json(silent=True) or request.form
    identifier, id_err = validate_auth_identifier(data.get("identifier", ""))
    reset_code = str(data.get("reset_code", "")).strip()
    new_password = data.get("new_password", "")
    confirm_password = data.get("confirm_password", "")

    field_errors = {}
    if id_err:
        field_errors["identifier"] = id_err
    if not re.match(r"^\d{6}$", reset_code):
        field_errors["reset_code"] = "Please enter the valid 6-digit verification code."
    if not new_password:
        field_errors["new_password"] = "New password is required."
    elif len(new_password) < 6:
        field_errors["new_password"] = "New password must be at least 6 characters long."
    if confirm_password != new_password:
        field_errors["confirm_password"] = "Passwords do not match."

    if field_errors:
        first_err = next(iter(field_errors.values()))
        return jsonify({"success": False, "error": first_err, "field_errors": field_errors}), 400

    user = get_user_by_email_or_username(identifier)
    if not user:
        return jsonify({"success": False, "error": "Account not found."}), 404

    if user.get("status") == "blocked":
        return jsonify({"success": False, "error": "This account is deactivated. Please contact the administrator."}), 403

    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    is_valid, reason = verify_and_consume_reset_token(user["id"], reset_code, now_iso)
    if not is_valid:
        return jsonify({"success": False, "error": reason, "field_errors": {"reset_code": reason}}), 400

    update_user_password(user["id"], generate_password_hash(new_password))
    return jsonify({
        "success": True,
        "message": "Password reset successfully! You can now sign in with your new password.",
        "redirect_url": url_for("login_page")
    }), 200

@app.route("/api/auth/logout", methods=["POST"])
def api_logout():
    session.clear()
    return jsonify({"success": True, "message": "Logged out successfully.", "redirect_url": url_for("login_page")})

@app.route("/api/auth/me", methods=["GET"])
def api_current_user():
    user = get_current_user()
    if not user:
        return jsonify({"success": False, "authenticated": False, "user": None}), 200
    return jsonify({
        "success": True,
        "authenticated": True,
        "user": {
            "id": user["id"],
            "username": user["username"],
            "email": user["email"],
            "full_name": user["full_name"],
            "role": user["role"]
        }
    }), 200

@app.route("/api/auth/profile", methods=["POST"])
@login_required
def api_update_profile():
    user = get_current_user()
    data = request.get_json() or request.form
    full_name = data.get("full_name", "").strip()
    email = data.get("email", "").strip().lower()

    if not full_name or not email:
        return jsonify({"success": False, "error": "Name and email cannot be empty."}), 400

    # If email changed, check not taken
    existing = get_user_by_email_or_username(email)
    if existing and existing["id"] != user["id"]:
        return jsonify({"success": False, "error": "Email is already taken by another account."}), 409

    update_user_profile(user["id"], full_name, email)
    return jsonify({"success": True, "message": "Profile updated successfully."})

@app.route("/api/auth/change-password", methods=["POST"])
@login_required
def api_change_password():
    user = get_current_user()
    data = request.get_json() or request.form
    old_pw = data.get("old_password", "")
    new_pw = data.get("new_password", "")
    confirm_pw = data.get("confirm_password", "")

    if not old_pw or not new_pw:
        return jsonify({"success": False, "error": "Both current and new passwords are required."}), 400

    # Fetch full record with password_hash
    full_user = get_user_by_email_or_username(user["username"])
    if not check_password_hash(full_user["password_hash"], old_pw):
        return jsonify({"success": False, "error": "Current password is incorrect."}), 401

    if len(new_pw) < 6:
        return jsonify({"success": False, "error": "New password must be at least 6 characters long."}), 400

    if new_pw != confirm_pw:
        return jsonify({"success": False, "error": "New password confirmation does not match."}), 400

    new_hash = generate_password_hash(new_pw)
    update_user_password(user["id"], new_hash)
    return jsonify({"success": True, "message": "Password changed successfully."})

# -------------------------------------------------------------
# Plants REST API
# -------------------------------------------------------------

@app.route("/api/plants", methods=["GET"])
def api_get_plants():
    """Returns list of plants with optional category, search, and sorting."""
    category = request.args.get("category", "")
    search = request.args.get("search", "")
    sort = request.args.get("sort", "asc")
    plants = get_all_plants(category=category, search=search, sort=sort)
    return jsonify({
        "success": True,
        "count": len(plants),
        "plants": plants
    })

@app.route("/api/plants/<id_or_slug>", methods=["GET"])
def api_get_plant_item(id_or_slug):
    """Fetch single plant details by ID or Slug."""
    plant = None
    if id_or_slug.isdigit():
        plant = get_plant_by_id(int(id_or_slug))
    if not plant:
        plant = get_plant_by_slug(id_or_slug)
    if not plant:
        return jsonify({"success": False, "error": "Plant species not found."}), 404
    return jsonify({"success": True, "plant": plant})

@app.route("/api/categories", methods=["GET"])
def api_get_categories():
    """Returns distinct plant categories."""
    cats = get_all_categories()
    return jsonify({"success": True, "categories": cats})

# -------------------------------------------------------------
# Favorites REST API
# -------------------------------------------------------------

@app.route("/api/favorites", methods=["GET"])
@login_required
def api_get_favorites():
    user = get_current_user()
    favs = get_user_favorites(user["id"])
    return jsonify({"success": True, "count": len(favs), "favorites": favs})

@app.route("/api/favorites/<int:plant_id>", methods=["POST"])
@login_required
def api_toggle_favorite(plant_id):
    user = get_current_user()
    is_fav = is_plant_favorite(user["id"], plant_id)
    if is_fav:
        remove_user_favorite(user["id"], plant_id)
        return jsonify({"success": True, "action": "removed", "is_favorite": False, "message": "Removed from favorites."})
    else:
        add_user_favorite(user["id"], plant_id)
        return jsonify({"success": True, "action": "added", "is_favorite": True, "message": "Added to favorites."})

@app.route("/api/favorites/<int:plant_id>", methods=["DELETE"])
@login_required
def api_delete_favorite(plant_id):
    user = get_current_user()
    remove_user_favorite(user["id"], plant_id)
    return jsonify({"success": True, "is_favorite": False, "message": "Removed from favorites."})

# -------------------------------------------------------------
# History & Feedback REST API
# -------------------------------------------------------------

@app.route("/api/history", methods=["GET"])
@login_required
def api_get_history():
    user = get_current_user()
    limit = int(request.args.get("limit", 50))
    history = get_user_history(user["id"], limit=limit)
    return jsonify({"success": True, "count": len(history), "history": history})

@app.route("/api/feedback", methods=["POST"])
def api_submit_feedback():
    data = request.get_json() or request.form
    user_id = session.get("user_id")
    history_id = data.get("history_id")
    plant_id = data.get("plant_id")
    is_helpful = bool(data.get("is_helpful", True))
    reason = data.get("reason")
    comment = data.get("comment")

    fid = add_feedback(
        user_id=user_id,
        history_id=history_id,
        plant_id=plant_id,
        is_helpful=is_helpful,
        reason=reason,
        comment=comment
    )
    return jsonify({"success": True, "message": "Thank you for your valuable feedback!", "feedback_id": fid})

# -------------------------------------------------------------
# Admin Management REST API
# -------------------------------------------------------------

@app.route("/api/admin/users", methods=["GET"])
@admin_required
def api_admin_users():
    users = get_all_users()
    return jsonify({"success": True, "count": len(users), "users": users})

@app.route("/api/admin/users/<int:user_id>/status", methods=["PUT"])
@admin_required
def api_admin_toggle_user_status(user_id):
    curr_user = get_current_user()
    if curr_user["id"] == user_id:
        return jsonify({"success": False, "error": "You cannot change status of your own account."}), 400
    data = request.get_json() or request.form
    new_status = data.get("status", "active")
    update_user_status(user_id, new_status)
    return jsonify({"success": True, "message": f"User status updated to {new_status}."})

@app.route("/api/admin/users/<int:user_id>", methods=["DELETE"])
@admin_required
def api_admin_delete_user(user_id):
    curr_user = get_current_user()
    if curr_user["id"] == user_id:
        return jsonify({"success": False, "error": "You cannot delete your own admin account."}), 400
    delete_user(user_id)
    return jsonify({"success": True, "message": "User deleted successfully."})

@app.route("/api/admin/plants", methods=["POST"])
@admin_required
def api_admin_create_plant():
    curr_user = get_current_user()
    if not curr_user or curr_user.get("role") != "admin":
        return jsonify({"success": False, "error": "Only administrator accounts can add new plant species."}), 403

    # Support JSON or multipart/form-data
    if request.is_json:
        data = request.get_json() or {}
    else:
        data = request.form.to_dict()

    required = ["common_name", "scientific_name", "local_name", "category", "description", "traditional_uses", "medicinal_parts"]
    for r in required:
        if not data.get(r) or not str(data.get(r)).strip():
            return jsonify({"success": False, "error": f"{r.replace('_', ' ').title()} is required."}), 400

    import re
    raw_slug = data.get("slug") or data["common_name"].strip().lower()
    slug = re.sub(r'[^a-zA-Z0-9\s-]', '', raw_slug).strip().lower()
    slug = re.sub(r'[\s-]+', '-', slug)
    if not slug:
        slug = f"plant-{int(time.time())}"

    # Ensure slug uniqueness
    if get_plant_by_slug(slug):
        slug = f"{slug}-{int(time.time())}"

    # Collect and validate AT LEAST 4 PHOTOS
    upload_dir = ROOT_DIR / "api" / "static" / "images" / "plants"
    upload_dir.mkdir(parents=True, exist_ok=True)

    collected_photos = []

    # 1. Check individual file/URL slots (photo_1 .. photo_4)
    file_slots = ["photo_1", "photo_2", "photo_3", "photo_4"]
    for idx, slot_name in enumerate(file_slots, start=1):
        file = request.files.get(slot_name)
        if file and file.filename.strip():
            ext = Path(file.filename).suffix.lower()
            if ext not in [".jpg", ".jpeg", ".png", ".webp"]:
                ext = ".jpg"
            filename = f"{slug}_{idx}{ext}"
            filepath = upload_dir / filename
            file.save(str(filepath))
            collected_photos.append(f"/static/images/plants/{filename}")
        else:
            url_val = data.get(f"photo_url_{idx}") or (data.get("image_url") if idx == 1 else data.get(f"image_url_{idx}"))
            if url_val and url_val.strip():
                collected_photos.append(url_val.strip())

    # 2. Check general multiple files input 'photos' if fewer than 4 collected
    if len(collected_photos) < 4 and "photos" in request.files:
        extra_files = request.files.getlist("photos")
        for f in extra_files:
            if f and f.filename.strip() and len(collected_photos) < 10:
                idx = len(collected_photos) + 1
                ext = Path(f.filename).suffix.lower()
                if ext not in [".jpg", ".jpeg", ".png", ".webp"]:
                    ext = ".jpg"
                filename = f"{slug}_{idx}{ext}"
                filepath = upload_dir / filename
                f.save(str(filepath))
                collected_photos.append(f"/static/images/plants/{filename}")

    # 3. Check extra photo slots (photo_5 .. photo_8)
    for extra_idx in range(5, 9):
        f = request.files.get(f"photo_{extra_idx}")
        if f and f.filename.strip():
            ext = Path(f.filename).suffix.lower()
            if ext not in [".jpg", ".jpeg", ".png", ".webp"]:
                ext = ".jpg"
            filename = f"{slug}_{extra_idx}{ext}"
            filepath = upload_dir / filename
            f.save(str(filepath))
            collected_photos.append(f"/static/images/plants/{filename}")
        else:
            url_extra = data.get(f"photo_url_{extra_idx}") or data.get(f"image_url_{extra_idx}")
            if url_extra and url_extra.strip():
                collected_photos.append(url_extra.strip())

    # Strict Validation: AT LEAST 4 PHOTOS MUST BE PROVIDED
    if len(collected_photos) < 4:
        return jsonify({
            "success": False,
            "error": f"At least 4 photos of the plant are required. Only {len(collected_photos)} photo(s) provided. Please upload or specify all 4 specimen photos."
        }), 400

    plant_data = dict(data)
    plant_data["slug"] = slug
    plant_data["image_url"] = collected_photos[0]
    plant_data["image_url_2"] = collected_photos[1]
    plant_data["image_url_3"] = collected_photos[2]
    plant_data["image_url_4"] = collected_photos[3]

    new_id = create_plant(plant_data)
    return jsonify({
        "success": True,
        "message": f"Plant '{data['common_name']}' added successfully with {len(collected_photos)} photos.",
        "plant_id": new_id,
        "slug": slug
    }), 201

@app.route("/api/admin/plants/<int:plant_id>", methods=["PUT", "POST"])
@admin_required
def api_admin_update_plant(plant_id):
    curr_user = get_current_user()
    if not curr_user or curr_user.get("role") != "admin":
        return jsonify({"success": False, "error": "Only administrator accounts can update plants."}), 403

    existing = get_plant_by_id(plant_id)
    if not existing:
        return jsonify({"success": False, "error": "Plant not found."}), 404

    if request.is_json:
        data = request.get_json() or {}
    else:
        data = request.form.to_dict()

    plant_data = dict(existing)
    plant_data.update(data)

    slug = existing["slug"]
    upload_dir = ROOT_DIR / "api" / "static" / "images" / "plants"
    upload_dir.mkdir(parents=True, exist_ok=True)

    file_slots = ["photo_1", "photo_2", "photo_3", "photo_4"]
    for idx, slot_name in enumerate(file_slots, start=1):
        file = request.files.get(slot_name)
        if file and file.filename.strip():
            ext = Path(file.filename).suffix.lower()
            if ext not in [".jpg", ".jpeg", ".png", ".webp"]:
                ext = ".jpg"
            filename = f"{slug}_{idx}{ext}"
            filepath = upload_dir / filename
            file.save(str(filepath))
            col_name = "image_url" if idx == 1 else f"image_url_{idx}"
            plant_data[col_name] = f"/static/images/plants/{filename}"
        else:
            url_val = data.get(f"photo_url_{idx}") or (data.get("image_url") if idx == 1 else data.get(f"image_url_{idx}"))
            if url_val and url_val.strip():
                col_name = "image_url" if idx == 1 else f"image_url_{idx}"
                plant_data[col_name] = url_val.strip()

    update_plant(plant_id, plant_data)
    return jsonify({"success": True, "message": "Plant updated successfully."})

@app.route("/api/admin/plants/<int:plant_id>", methods=["DELETE"])
@admin_required
def api_admin_delete_plant(plant_id):
    delete_plant(plant_id)
    return jsonify({"success": True, "message": "Plant removed successfully."})

@app.route("/api/admin/identifications", methods=["GET"])
@admin_required
def api_admin_identifications():
    plant_filter = request.args.get("plant")
    user_filter = request.args.get("user")
    limit = int(request.args.get("limit", 100))
    identifications = get_all_identifications(limit=limit, plant_filter=plant_filter, user_filter=user_filter)
    return jsonify({"success": True, "count": len(identifications), "identifications": identifications})

@app.route("/api/admin/feedback", methods=["GET"])
@admin_required
def api_admin_feedback():
    fb = get_all_feedback()
    return jsonify({"success": True, "count": len(fb), "feedback": fb})

@app.route("/api/admin/feedback/<int:feedback_id>", methods=["PUT"])
@admin_required
def api_admin_update_feedback(feedback_id):
    data = request.get_json() or request.form
    status = data.get("status", "reviewed")
    update_feedback_status(feedback_id, status)
    return jsonify({"success": True, "message": f"Feedback marked as {status}."})

@app.route("/api/admin/analytics", methods=["GET"])
@admin_required
def api_admin_analytics():
    analytics = get_admin_analytics_data()
    return jsonify({"success": True, "analytics": analytics})

@app.route("/api/admin/settings", methods=["GET", "POST"])
@admin_required
def api_admin_settings():
    if request.method == "POST":
        data = request.get_json() or request.form
        for k, v in data.items():
            update_system_setting(k, str(v))
        return jsonify({"success": True, "message": "System settings updated successfully."})
    settings = get_all_system_settings()
    return jsonify({"success": True, "settings": settings})

# -------------------------------------------------------------
# Plant Image Serving (Guarantees 3 images for all 50 plants)
# -------------------------------------------------------------

@app.route("/plant-image/<id_or_slug>/<int:img_idx>")
def serve_plant_image(id_or_slug, img_idx):
    """
    Unified route to serve 4+ high-res images for all plants.
    - Custom / uploaded plants: serves uploaded specimen files or static image assets
    - AI classes: serves original PNG leaf photographs from dataset
    - Additional curated species: serves high-res botanical specimen assets
    """
    plant = None
    if id_or_slug.isdigit():
        plant = get_plant_by_id(int(id_or_slug))
    if not plant:
        plant = get_plant_by_slug(id_or_slug)

    if not plant:
        return "Plant not found", 404

    slug = plant.get("slug")
    specimen_idx = img_idx + 1

    # 1. Check direct image_url columns from database
    img_columns = [
        plant.get("image_url"),
        plant.get("image_url_2"),
        plant.get("image_url_3"),
        plant.get("image_url_4")
    ]
    if 0 <= img_idx < len(img_columns) and img_columns[img_idx]:
        col_val = str(img_columns[img_idx]).strip()
        if col_val.startswith("/static/"):
            rel_path = col_val[len("/static/"):]
            file_path = ROOT_DIR / "api" / "static" / rel_path
            if file_path.exists():
                return send_from_directory(str(file_path.parent), file_path.name)
        elif col_val.startswith("http://") or col_val.startswith("https://"):
            return redirect(col_val)

    # 2. Specimen image files in static directory (supports 1, 2, 3, 4, etc.)
    static_img_dir = ROOT_DIR / "api" / "static" / "images" / "plants"
    for ext in [".png", ".jpg", ".jpeg", ".webp"]:
        candidate_filename = f"{slug}_{specimen_idx}{ext}"
        if (static_img_dir / candidate_filename).exists():
            return send_from_directory(str(static_img_dir), candidate_filename)

    # 3. AI dataset class (serves distinct leaf photograph from dataset)
    ai_class = plant.get("ai_class_name")
    if ai_class and ai_class in config.CLASSES:
        class_dir = config.DATASET_DIR / ai_class
        if class_dir.exists():
            files = sorted([f for f in class_dir.iterdir() if f.suffix.lower() in {".png", ".jpg", ".jpeg"}])
            if files:
                idx = img_idx % len(files)
                return send_from_directory(str(class_dir), files[idx].name)

    # 4. Fallback to candidate_single (e.g. slug_1.ext) or cycling specimen_idx
    specimen_idx_cycle = (img_idx % 3) + 1
    for ext in [".png", ".jpg", ".jpeg", ".webp"]:
        candidate_cycle = f"{slug}_{specimen_idx_cycle}{ext}"
        if (static_img_dir / candidate_cycle).exists():
            return send_from_directory(str(static_img_dir), candidate_cycle)
        candidate_single = f"{slug}_1{ext}"
        if (static_img_dir / candidate_single).exists():
            return send_from_directory(str(static_img_dir), candidate_single)

    # 5. Fallback to sample image if available
    fallback_dir = config.DATASET_DIR / "Neem"
    if fallback_dir.exists():
        files = sorted([f for f in fallback_dir.iterdir() if f.suffix.lower() in {".png", ".jpg", ".jpeg"}])
        if files:
            return send_from_directory(str(fallback_dir), files[img_idx % len(files)].name)

    return "Image not found", 404

# -------------------------------------------------------------
# PRESERVED EXISTING IDENTIFICATION & DATASET ENDPOINTS
# (CRITICAL: Do not alter existing prediction logic/preprocessing)
# -------------------------------------------------------------

@app.route("/api/classes", methods=["GET"])
def get_classes():
    """Returns list of all supported 24 plant species."""
    return jsonify({
        "success": True,
        "count": len(config.CLASSES),
        "classes": config.CLASSES
    })

@app.route("/api/plant/<plant_name>", methods=["GET"])
def plant_details(plant_name):
    """Direct database lookup for curated Ayurvedic knowledge."""
    info = get_plant_info(plant_name)
    return jsonify({
        "success": True,
        "data": info
    })

@app.route("/api/predict", methods=["POST"])
def predict_endpoint():
    """
    POST /api/predict
    Multipart form-data with 'image' file field.
    Returns prediction, confidence %, confidence flag, inference time, and curated Ayurvedic information.
    Saves history record to database for monitoring & user dashboard.
    """
    global predictor
    if predictor is None:
        try:
            predictor = get_predictor()
        except Exception as e:
            return jsonify({
                "success": False,
                "error": f"Model is not ready: {str(e)}. Train a model first."
            }), 500

    if "image" not in request.files:
        return jsonify({
            "success": False,
            "error": "No image field found in multipart/form-data request."
        }), 400

    file = request.files["image"]
    if file.filename == "":
        return jsonify({
            "success": False,
            "error": "No selected file provided."
        }), 400

    try:
        # Read image bytes
        image_bytes = file.read()
        threshold_param = request.form.get("threshold", None)
        threshold = float(threshold_param) if threshold_param else config.CONFIDENCE_THRESHOLD

        # Perform prediction (Model is NOT reloaded; warm execution)
        result = predictor.predict(image_bytes, confidence_threshold=threshold)

        if not result.get("success"):
            return jsonify({
                "success": False,
                "error": result.get("error"),
                "message": result.get("message")
            }), 400

        # Resolve plant record for ID and slug lookup
        predicted_plant_name = result.get("plant") or result.get("raw_candidate") or result.get("candidate_plant")
        plant_record = None
        if predicted_plant_name:
            plant_record = get_plant_info(predicted_plant_name)

        plant_id = plant_record.get("id") if plant_record else None
        plant_slug = plant_record.get("slug") if plant_record else None

        # Log identification to history table (User or Guest)
        current_user_id = session.get("user_id")
        history_id = None
        try:
            history_id = log_identification(
                user_id=current_user_id,
                plant_id=plant_id,
                predicted_class=result.get("plant") or result.get("raw_candidate") or "Unknown",
                image_path=file.filename or "upload.png",
                confidence=result.get("confidence", 0.0),
                confidence_percent=result.get("confidence_percent", 0.0),
                is_accepted=result.get("is_accepted", False),
                inference_time_ms=result.get("inference_time_ms", 0.0)
            )
        except Exception as err:
            print(f"[History Log Warning] {err}")

        # Construct standard response with confidence-based handling
        # Preserves all existing keys + enhances with plant_id and history_id
        return jsonify({
            "success": True,
            "plant": result.get("plant"),
            "raw_candidate": result.get("raw_candidate"),
            "candidate_plant": result.get("candidate_plant"),
            "plant_id": plant_id,
            "plant_slug": plant_slug,
            "history_id": history_id,
            "confidence": result.get("confidence"),
            "confidence_percent": result.get("confidence_percent"),
            "confidence_tier": result.get("confidence_tier"),
            "range_id": result.get("range_id"),
            "result_text": result.get("result_text"),
            "display_message": result.get("display_message"),
            "status_badge": result.get("status_badge"),
            "is_accepted": result.get("is_accepted", False),
            "is_confident": result.get("is_confident", False),
            "confidence_threshold": threshold,
            "inference_time_ms": result.get("inference_time_ms"),
            "image_format": result.get("image_format", "PNG"),
            "dataset_match": result.get("dataset_match"),
            "message": result.get("message"),
            "top_predictions": result.get("top_predictions", []),
            "ayurvedic_info": result.get("ayurvedic_info") or result.get("suggested_info"),
            "suggested_info": result.get("suggested_info"),
            "diagnostic": result.get("diagnostic")
        }), 200

    except Exception as e:
        return jsonify({
            "success": False,
            "error": f"Prediction failed: {str(e)}"
        }), 500

@app.route("/api/dataset-images", methods=["GET"])
def get_dataset_images():
    """Returns all 24 classes and their 4 PNG images in Plant_leafs_Dataset."""
    result = {}
    for c in config.CLASSES:
        class_dir = config.DATASET_DIR / c
        if class_dir.exists():
            files = sorted([f.name for f in class_dir.glob("*.png")])
            result[c] = files
    return jsonify({
        "success": True,
        "count": len(config.CLASSES),
        "classes": config.CLASSES,
        "dataset_images": result
    })

@app.route("/sample-image/<class_name>/<int:img_num>")
def get_sample_image(class_name, img_num):
    """Utility route to serve sample images for easy browser testing."""
    if class_name not in config.CLASSES:
        return "Class not found", 404
    class_dir = config.DATASET_DIR / class_name
    files = sorted([f for f in class_dir.iterdir() if f.suffix.lower() in {".png", ".jpg", ".jpeg"}])
    if 0 <= img_num < len(files):
        return send_from_directory(str(class_dir), files[img_num].name)
    return "Image index out of range", 404

@app.route("/sample-image-file/<class_name>/<filename>")
def get_sample_image_file(class_name, filename):
    """Direct route to serve a specific PNG filename from dataset class folder."""
    if class_name not in config.CLASSES:
        return "Class not found", 404
    class_dir = config.DATASET_DIR / class_name
    file_path = class_dir / filename
    if file_path.exists() and file_path.is_file():
        return send_from_directory(str(class_dir), filename)
    return "Image file not found", 404

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    print(f"\n=======================================================")
    print(f"AYURLEAF Web Server Running: http://127.0.0.1:{port}")
    print(f"=======================================================\n")
    app.run(host="127.0.0.1", port=port, debug=False)
