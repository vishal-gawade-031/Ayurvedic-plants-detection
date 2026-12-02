import sqlite3
import os
import sys
from pathlib import Path
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src import config

def get_connection():
    """Returns database connection based on config."""
    if config.USE_MYSQL:
        try:
            import mysql.connector
            return mysql.connector.connect(**config.MYSQL_CONFIG)
        except ImportError:
            raise ImportError("mysql-connector-python is required when USE_MYSQL=True. Install with: pip install mysql-connector-python")
    else:
        conn = sqlite3.connect(str(config.SQLITE_DB_PATH))
        conn.row_factory = sqlite3.Row
        return conn

def init_db():
    """Initializes the database schema and seeds curated Ayurvedic data and 50 plants."""
    schema_path = config.DATABASE_DIR / "schema.sql"
    seed_path = config.DATABASE_DIR / "seed_data.sql"
    
    if schema_path.exists() and seed_path.exists():
        with open(schema_path, "r", encoding="utf-8") as f:
            schema_sql = f.read()
        with open(seed_path, "r", encoding="utf-8") as f:
            seed_sql = f.read()
            
        conn = get_connection()
        try:
            cursor = conn.cursor()
            if not config.USE_MYSQL:
                cursor.executescript(schema_sql)
                cursor.executescript(seed_sql)
            else:
                for statement in schema_sql.split(";"):
                    if statement.strip():
                        cursor.execute(statement)
                for statement in seed_sql.split(";"):
                    if statement.strip():
                        cursor.execute(statement)
            conn.commit()
        finally:
            conn.close()

    # Run upgrade & seed for users, 50 plants, favorites, history, feedback, settings
    from database.seed_plants import upgrade_and_seed
    upgrade_and_seed()

def build_how_to_use(prep, parts, uses):
    parts_str = f"Usable Parts: {parts}. " if parts else ""
    prep_str = f"Preparation & Intake: {prep}. " if prep else ""
    uses_str = f"Primary Health Benefit: {uses.split('.')[0].strip()}." if uses else ""
    combined = (parts_str + prep_str + uses_str).strip()
    return combined or "Can be consumed as a fresh leaf infusion (herbal tea), applied topically as a soothing poultice or paste, or taken as dietary churna under Ayurvedic guidance."

def get_plant_info(plant_name):
    """
    Fetches curated Ayurvedic information for a given plant class name.
    Strictly queries database - does NOT generate information via LLMs.
    Backwards compatible with predictor and existing scripts.
    """
    conn = get_connection()
    try:
        cursor = conn.cursor()
        
        # 1. Query legacy ayurvedic_plants first (guarantees exact fields and ASCII compatibility for predict.py)
        cursor.execute("SELECT * FROM ayurvedic_plants WHERE LOWER(plant_name) = LOWER(?)", (plant_name,))
        legacy_row = cursor.fetchone()
        
        # 2. Query modern plants table for ID, slug, category, and images
        cursor.execute("""
        SELECT * FROM plants 
        WHERE LOWER(ai_class_name) = LOWER(?) 
           OR LOWER(common_name) LIKE LOWER(?) 
           OR LOWER(slug) = LOWER(?)
        LIMIT 1
        """, (plant_name, f"%{plant_name}%", plant_name))
        modern_row = cursor.fetchone()
        modern_dict = dict(modern_row) if modern_row else {}

        if legacy_row:
            d = dict(legacy_row)
            d["found"] = True
            d["id"] = modern_dict.get("id")
            d["slug"] = modern_dict.get("slug")
            d["local_name"] = modern_dict.get("local_name", d.get("common_names"))
            d["category"] = modern_dict.get("category", d.get("family"))
            d["image_url"] = modern_dict.get("image_url")
            d["image_url_2"] = modern_dict.get("image_url_2")
            d["image_url_3"] = modern_dict.get("image_url_3")
            d["image_url_4"] = modern_dict.get("image_url_4")
            d["how_humans_can_use"] = build_how_to_use(
                d.get("traditional_preparation") or modern_dict.get("traditional_preparation"),
                d.get("plant_parts") or modern_dict.get("medicinal_parts"),
                d.get("traditionally_documented_uses") or modern_dict.get("traditional_uses")
            )
            d["disclaimer"] = (
                "Plant identification is an AI-assisted prediction and may be incorrect. "
                "Do not consume or use an unidentified plant based solely on this prediction. "
                "Consult a qualified healthcare/Ayurveda professional for medicinal use."
            )
            return d

        if modern_row:
            d = dict(modern_row)
            how_to_use = build_how_to_use(
                d.get("traditional_preparation"),
                d.get("medicinal_parts"),
                d.get("traditional_uses")
            )
            return {
                "id": d.get("id"),
                "slug": d.get("slug"),
                "plant_name": d.get("common_name"),
                "found": True,
                "botanical_name": d.get("scientific_name"),
                "common_names": d.get("common_name"),
                "local_name": d.get("local_name"),
                "family": d.get("category"),
                "category": d.get("category"),
                "description": d.get("description"),
                "traditionally_documented_uses": d.get("traditional_uses"),
                "plant_parts": d.get("medicinal_parts"),
                "traditional_preparation": d.get("traditional_preparation") or "Kashayam (decoction), Churna, or fresh leaf Swarasa.",
                "precautions": d.get("precautions") or "Use under qualified practitioner guidance.",
                "reference_sources": d.get("reference_sources") or "Ayurvedic Pharmacopoeia of India.",
                "how_humans_can_use": how_to_use,
                "image_url": d.get("image_url"),
                "image_url_2": d.get("image_url_2"),
                "image_url_3": d.get("image_url_3"),
                "image_url_4": d.get("image_url_4"),
                "disclaimer": (
                    "Plant identification is an AI-assisted prediction and may be incorrect. "
                    "Do not consume or use an unidentified plant based solely on this prediction. "
                    "Consult a qualified healthcare/Ayurveda professional for medicinal use."
                )
            }

        # 3. Not found
        return {
            "plant_name": plant_name,
            "found": False,
            "botanical_name": "Information not available in the current knowledge base.",
            "common_names": "Information not available in the current knowledge base.",
            "family": "Information not available in the current knowledge base.",
            "description": "Information not available in the current knowledge base.",
            "traditionally_documented_uses": "Information not available in the current knowledge base.",
            "plant_parts": "Information not available in the current knowledge base.",
            "traditional_preparation": "Information not available in the current knowledge base.",
            "precautions": "Information not available in the current knowledge base.",
            "reference_sources": "Information not available in the current knowledge base.",
            "disclaimer": (
                "Plant identification is an AI-assisted prediction and may be incorrect. "
                "Do not consume or use an unidentified plant based solely on this prediction. "
                "Consult a qualified healthcare/Ayurveda professional for medicinal use."
            )
        }
    finally:
        conn.close()

# -------------------------------------------------------------
# Additional Application Query Helpers
# -------------------------------------------------------------

def get_all_plants(category=None, search=None, sort="asc"):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        sql = "SELECT * FROM plants WHERE 1=1"
        params = []
        if category and category.lower() != "all":
            sql += " AND LOWER(category) = LOWER(?)"
            params.append(category)
        if search:
            search_pattern = f"%{search.strip().lower()}%"
            sql += " AND (LOWER(common_name) LIKE ? OR LOWER(scientific_name) LIKE ? OR LOWER(local_name) LIKE ?)"
            params.extend([search_pattern, search_pattern, search_pattern])
            
        order_dir = "DESC" if sort.lower() == "desc" else "ASC"
        sql += f" ORDER BY common_name {order_dir}"
        
        cursor.execute(sql, params)
        rows = cursor.fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()

def get_plant_by_id(plant_id):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM plants WHERE id = ?", (plant_id,))
        row = cursor.fetchone()
        if not row:
            return None
        d = dict(row)
        d["how_humans_can_use"] = build_how_to_use(
            d.get("traditional_preparation"),
            d.get("medicinal_parts"),
            d.get("traditional_uses")
        )
        return d
    finally:
        conn.close()

def get_plant_by_slug(slug):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM plants WHERE slug = ?", (slug,))
        row = cursor.fetchone()
        if not row:
            return None
        d = dict(row)
        d["how_humans_can_use"] = build_how_to_use(
            d.get("traditional_preparation"),
            d.get("medicinal_parts"),
            d.get("traditional_uses")
        )
        return d
    finally:
        conn.close()

def get_related_plants(plant_id, category, limit=3):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM plants WHERE category = ? AND id != ? ORDER BY id ASC LIMIT ?",
            (category, plant_id, limit)
        )
        rows = cursor.fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()

def get_all_categories():
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT DISTINCT category FROM plants ORDER BY category ASC")
        rows = cursor.fetchall()
        return [r["category"] for r in rows]
    finally:
        conn.close()

# Users
def get_user_by_id(user_id):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT id, username, email, full_name, role, status, created_at FROM users WHERE id = ?", (user_id,))
        row = cursor.fetchone()
        return dict(row) if row else None
    finally:
        conn.close()

def get_user_by_email_or_username(identifier):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM users WHERE LOWER(email) = LOWER(?) OR LOWER(username) = LOWER(?)",
            (identifier, identifier)
        )
        row = cursor.fetchone()
        return dict(row) if row else None
    finally:
        conn.close()

# Favorites
def get_user_favorites(user_id):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("""
        SELECT p.*, f.created_at as favorited_at
        FROM favorites f
        JOIN plants p ON f.plant_id = p.id
        WHERE f.user_id = ?
        ORDER BY f.created_at DESC
        """, (user_id,))
        rows = cursor.fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()

def is_plant_favorite(user_id, plant_id):
    if not user_id:
        return False
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT 1 FROM favorites WHERE user_id = ? AND plant_id = ?", (user_id, plant_id))
        return cursor.fetchone() is not None
    finally:
        conn.close()

def add_user_favorite(user_id, plant_id):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("INSERT OR IGNORE INTO favorites (user_id, plant_id) VALUES (?, ?)", (user_id, plant_id))
        conn.commit()
        return True
    finally:
        conn.close()

def remove_user_favorite(user_id, plant_id):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM favorites WHERE user_id = ? AND plant_id = ?", (user_id, plant_id))
        conn.commit()
        return True
    finally:
        conn.close()

# Identification History
def log_identification(user_id, plant_id, predicted_class, image_path, confidence, confidence_percent, is_accepted, inference_time_ms):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("""
        INSERT INTO identification_history (
            user_id, plant_id, predicted_class, image_path, confidence,
            confidence_percent, is_accepted, inference_time_ms
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (user_id, plant_id, predicted_class, image_path, confidence, confidence_percent, 1 if is_accepted else 0, inference_time_ms))
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()

def get_user_history(user_id, limit=50):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("""
        SELECT h.*, p.common_name, p.scientific_name, p.category, p.image_url, p.slug
        FROM identification_history h
        LEFT JOIN plants p ON h.plant_id = p.id
        WHERE h.user_id = ?
        ORDER BY h.created_at DESC
        LIMIT ?
        """, (user_id, limit))
        rows = cursor.fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()

def create_user(username, email, full_name, password_hash, role='user'):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("""
        INSERT INTO users (username, email, full_name, password_hash, role, status)
        VALUES (?, ?, ?, ?, ?, 'active')
        """, (username, email, full_name, password_hash, role))
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()

def update_user_profile(user_id, full_name, email):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("""
        UPDATE users SET full_name = ?, email = ?, updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
        """, (full_name, email, user_id))
        conn.commit()
        return True
    finally:
        conn.close()

def update_user_password(user_id, password_hash):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("""
        UPDATE users SET password_hash = ?, updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
        """, (password_hash, user_id))
        conn.commit()
        return True
    finally:
        conn.close()

def create_password_reset_token(user_id, reset_code, expires_at):
    """Stores a new 6-digit password reset code and invalidates prior unused tokens for the user."""
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS password_resets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            reset_code VARCHAR(10) NOT NULL,
            expires_at TIMESTAMP NOT NULL,
            used BOOLEAN DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        );
        """)
        cursor.execute("UPDATE password_resets SET used = 1 WHERE user_id = ? AND used = 0", (user_id,))
        cursor.execute("""
        INSERT INTO password_resets (user_id, reset_code, expires_at, used)
        VALUES (?, ?, ?, 0)
        """, (user_id, reset_code, expires_at))
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()

def verify_and_consume_reset_token(user_id, reset_code, now_iso):
    """
    Validates an active, unexpired reset code for user_id and marks it used if valid.
    Returns (is_valid: bool, reason: str).
    """
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("""
        SELECT id, expires_at, used
        FROM password_resets
        WHERE user_id = ? AND reset_code = ?
        ORDER BY id DESC
        LIMIT 1
        """, (user_id, reset_code))
        row = cursor.fetchone()
        if not row:
            return False, "Invalid reset code. Please check the 6-digit code and try again."
        if row["used"]:
            return False, "This reset code has already been used. Please request a new code."
        if row["expires_at"] < now_iso:
            return False, "This reset code has expired. Please request a new code."

        cursor.execute("UPDATE password_resets SET used = 1 WHERE id = ?", (row["id"],))
        conn.commit()
        return True, "Verified"
    finally:
        conn.close()

def get_all_users():
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT id, username, email, full_name, role, status, created_at FROM users ORDER BY id ASC")
        rows = cursor.fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()

def update_user_status(user_id, status):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("UPDATE users SET status = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?", (status, user_id))
        conn.commit()
        return True
    finally:
        conn.close()

def delete_user(user_id):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM users WHERE id = ?", (user_id,))
        conn.commit()
        return True
    finally:
        conn.close()

# Plant CRUD
def create_plant(data):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        slug = data["slug"].strip().lower().replace(" ", "-")
        cursor.execute("""
        INSERT INTO plants (
            slug, common_name, scientific_name, local_name, category,
            description, traditional_uses, medicinal_parts, traditional_preparation,
            precautions, reference_sources, image_url, image_url_2, image_url_3, image_url_4, ai_class_name
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            slug, data["common_name"], data["scientific_name"], data["local_name"], data["category"],
            data["description"], data["traditional_uses"], data["medicinal_parts"],
            data.get("traditional_preparation", "Kashayam or Churna"),
            data.get("precautions", "Standard precautions"),
            data.get("reference_sources", "Ayurvedic Pharmacopoeia"),
            data.get("image_url", "/sample-image/Neem/0"),
            data.get("image_url_2", "/sample-image/Neem/1"),
            data.get("image_url_3", "/sample-image/Neem/2"),
            data.get("image_url_4", data.get("image_url", "/sample-image/Neem/0")),
            data.get("ai_class_name")
        ))
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()

def update_plant(plant_id, data):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("""
        UPDATE plants SET
            common_name = ?, scientific_name = ?, local_name = ?, category = ?,
            description = ?, traditional_uses = ?, medicinal_parts = ?,
            traditional_preparation = ?, precautions = ?, reference_sources = ?,
            image_url = ?, image_url_2 = ?, image_url_3 = ?, image_url_4 = ?, updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
        """, (
            data["common_name"], data["scientific_name"], data["local_name"], data["category"],
            data["description"], data["traditional_uses"], data["medicinal_parts"],
            data.get("traditional_preparation"), data.get("precautions"), data.get("reference_sources"),
            data.get("image_url"), data.get("image_url_2"), data.get("image_url_3"), data.get("image_url_4"),
            plant_id
        ))
        conn.commit()
        return True
    finally:
        conn.close()

def delete_plant(plant_id):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM plants WHERE id = ?", (plant_id,))
        conn.commit()
        return True
    finally:
        conn.close()

# Identifications & Monitoring
def get_all_identifications(limit=100, plant_filter=None, user_filter=None):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        sql = """
        SELECT h.*, u.username, u.email, u.full_name, p.common_name, p.scientific_name, p.slug
        FROM identification_history h
        LEFT JOIN users u ON h.user_id = u.id
        LEFT JOIN plants p ON h.plant_id = p.id
        WHERE 1=1
        """
        params = []
        if plant_filter:
            sql += " AND (LOWER(h.predicted_class) LIKE ? OR LOWER(p.common_name) LIKE ?)"
            pat = f"%{plant_filter.lower()}%"
            params.extend([pat, pat])
        if user_filter:
            sql += " AND (LOWER(u.username) LIKE ? OR LOWER(u.email) LIKE ?)"
            pat = f"%{user_filter.lower()}%"
            params.extend([pat, pat])
        sql += " ORDER BY h.created_at DESC LIMIT ?"
        params.append(limit)
        cursor.execute(sql, params)
        rows = cursor.fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()

# Feedback
def add_feedback(user_id, history_id, plant_id, is_helpful, reason=None, comment=None):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("""
        INSERT INTO feedback (user_id, history_id, plant_id, is_helpful, reason, comment, status)
        VALUES (?, ?, ?, ?, ?, ?, 'pending')
        """, (user_id, history_id, plant_id, 1 if is_helpful else 0, reason, comment))
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()

def get_all_feedback():
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("""
        SELECT f.*, u.username, u.email, u.full_name, p.common_name, p.scientific_name
        FROM feedback f
        LEFT JOIN users u ON f.user_id = u.id
        LEFT JOIN plants p ON f.plant_id = p.id
        ORDER BY f.created_at DESC
        """)
        rows = cursor.fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()

def update_feedback_status(feedback_id, status):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("UPDATE feedback SET status = ? WHERE id = ?", (status, feedback_id))
        conn.commit()
        return True
    finally:
        conn.close()

# Admin Analytics
def get_admin_analytics_data():
    conn = get_connection()
    try:
        cursor = conn.cursor()
        # Counts
        cursor.execute("SELECT COUNT(*) FROM users")
        total_users = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM plants")
        total_plants = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM identification_history")
        total_identifications = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM favorites")
        total_favorites = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM feedback")
        total_feedback = cursor.fetchone()[0]

        # Top identified plants
        cursor.execute("""
        SELECT COALESCE(p.common_name, h.predicted_class) as plant_name, COUNT(*) as scan_count
        FROM identification_history h
        LEFT JOIN plants p ON h.plant_id = p.id
        WHERE h.predicted_class IS NOT NULL
        GROUP BY plant_name
        ORDER BY scan_count DESC
        LIMIT 6
        """)
        top_plants = [dict(r) for r in cursor.fetchall()]

        # Average confidence
        cursor.execute("SELECT AVG(confidence_percent) FROM identification_history WHERE is_accepted = 1")
        avg_conf = cursor.fetchone()[0] or 0.0

        # Confidence distribution
        cursor.execute("SELECT COUNT(*) FROM identification_history WHERE confidence_percent >= 85")
        high_conf = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM identification_history WHERE confidence_percent >= 60 AND confidence_percent < 85")
        med_conf = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM identification_history WHERE confidence_percent < 60")
        low_conf = cursor.fetchone()[0]

        # Recent feedback summary
        cursor.execute("SELECT COUNT(*) FROM feedback WHERE is_helpful = 1")
        helpful_count = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM feedback WHERE is_helpful = 0")
        unhelpful_count = cursor.fetchone()[0]

        return {
            "total_users": total_users,
            "total_plants": total_plants,
            "total_identifications": total_identifications,
            "total_favorites": total_favorites,
            "total_feedback": total_feedback,
            "top_plants": top_plants,
            "average_confidence": round(avg_conf, 1),
            "confidence_distribution": {
                "high": high_conf,
                "medium": med_conf,
                "low": low_conf
            },
            "feedback_ratio": {
                "helpful": helpful_count,
                "unhelpful": unhelpful_count
            }
        }
    finally:
        conn.close()

# Settings
def get_all_system_settings():
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM system_settings")
        rows = cursor.fetchall()
        return {r["key"]: r["value"] for r in rows}
    finally:
        conn.close()

def update_system_setting(key, value):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("""
        INSERT INTO system_settings (key, value, updated_at)
        VALUES (?, ?, CURRENT_TIMESTAMP)
        ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = CURRENT_TIMESTAMP
        """, (key, value))
        conn.commit()
        return True
    finally:
        conn.close()

if __name__ == "__main__":
    init_db()
    print("Database initialized successfully.")
    info = get_plant_info("Neem")
    print(f"Sample lookup [Neem]: {info.get('botanical_name')}")
