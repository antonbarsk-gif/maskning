from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_DIR / "data"
DOCUMENTS_DIR = DATA_DIR / "documents"
DB_PATH = DATA_DIR / "maskning.sqlite3"
KNOWLEDGE_DIR = PROJECT_DIR / "knowledge"

MAX_UPLOAD_BYTES = 25 * 1024 * 1024
APP_TOKEN = "local-dev-token"
OLLAMA_URL = "http://localhost:11434/api/generate"
OLLAMA_MODEL = "qwen3:8b"
DISCLAIMER = (
    "Detta är ett tekniskt beslutsstöd. Det gör inte en juridiskt bindande "
    "sekretessprövning. Kontrollera alltid maskeringen innan utlämnande."
)

ALLOWED_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg", ".tif", ".tiff", ".docx"}
