import os
from pathlib import Path

# Base Paths
BASE_DIR = Path(__file__).resolve().parent.parent
DATASET_DIR = BASE_DIR / "Plant_leafs_Dataset" / "Plant_leafs_Dataset"
MODELS_DIR = BASE_DIR / "models"
REPORTS_DIR = BASE_DIR / "reports"
DATABASE_DIR = BASE_DIR / "database"

# Ensure runtime directories exist
MODELS_DIR.mkdir(parents=True, exist_ok=True)
REPORTS_DIR.mkdir(parents=True, exist_ok=True)
DATABASE_DIR.mkdir(parents=True, exist_ok=True)

# Dataset & Model Parameters
NUM_CLASSES = 49
IMG_SIZE = (224, 224)
BATCH_SIZE = 8
RANDOM_SEED = 42

# Confidence & Out-of-Distribution Rejection Threshold
# Predictions below this threshold are marked uncertain
CONFIDENCE_THRESHOLD = 0.40

# Image Quality Check Thresholds
MIN_IMAGE_DIM = 50
MIN_BRIGHTNESS = 5.0      # Lenient min brightness
MAX_BRIGHTNESS = 252.0    # Lenient max brightness (allows white background cutouts)
MIN_LAPLACIAN_VAR = 2.0   # Lenient blur threshold

# Canonical Class List (Folder names in dataset - 49 Botanical Classes)
CLASSES = [
    "AloeVera",
    "Amla",
    "Arjuna",
    "Arnica",
    "Ashwagandh",
    "BayLeaf",
    "Bibhitaki",
    "BlackCohosh",
    "Brahmi",
    "Calendula",
    "Cardamom",
    "Chamomile",
    "Chives",
    "Cinnamon",
    "Clove",
    "Comfrey",
    "Coriander",
    "Cumin",
    "CurryLeaf",
    "Dandelion",
    "Dill",
    "Elderberry",
    "Eucalyptus",
    "Fennel",
    "Fenugreek",
    "Garlic",
    "Giloy",
    "Ginger",
    "Ginseng",
    "Haritaki",
    "Jatamansi",
    "JohnsWort",
    "LemonBalm",
    "Lemongrass",
    "Licorice",
    "Mint",
    "Neem",
    "Perilla",
    "Rosemary",
    "Saffron",
    "Sage",
    "Shatavari",
    "Tarragon",
    "Thyme",
    "Tulshi",
    "Turmeric",
    "Valerian",
    "Vasaka",
    "Yarrow"
]

# Database Configurations
SQLITE_DB_PATH = DATABASE_DIR / "ayurleaf.db"
USE_MYSQL = False
MYSQL_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "",
    "database": "ayurleaf"
}
