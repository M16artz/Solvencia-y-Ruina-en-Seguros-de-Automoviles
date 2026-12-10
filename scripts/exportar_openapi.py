"""Exporta el contrato sin arrancar servidores ni ejecutar simulaciones."""
import json
import sys
from pathlib import Path
RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))
from seguros.presentacion.api.app import app

if __name__ == "__main__":
    destino = RAIZ / "docs" / "api" / "openapi.json"
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(json.dumps(app.openapi(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(destino)
