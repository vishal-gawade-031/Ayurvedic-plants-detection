-- ==========================================================
-- AYURLEAF – Curated Ayurvedic Medicinal Plant Database Schema
-- Compatible with MySQL (8.0+) and SQLite (3.x)
-- ==========================================================

CREATE TABLE IF NOT EXISTS ayurvedic_plants (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    plant_name VARCHAR(100) NOT NULL UNIQUE,
    botanical_name VARCHAR(150) NOT NULL,
    common_names TEXT NOT NULL,
    family VARCHAR(100) NOT NULL,
    description TEXT NOT NULL,
    traditionally_documented_uses TEXT NOT NULL,
    plant_parts VARCHAR(150) NOT NULL,
    traditional_preparation TEXT NOT NULL,
    precautions TEXT NOT NULL,
    reference_sources TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
