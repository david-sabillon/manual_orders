import json
from pathlib import Path

def get_config():
    """Carga la configuración de API y URL desde un archivo JSON (config.json)."""
    base_dir = Path(__file__).resolve().parent
    cfg_path = base_dir / "config.json"
    with cfg_path.open("r", encoding="utf-8") as f:
        return json.load(f)