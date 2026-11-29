"""Piezas comunes de las pruebas (no es una prueba: unittest solo junta los archivos test_*.py)."""
import shutil
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

NO_COPIAR = shutil.ignore_patterns(".git", ".github", "pruebas", "__pycache__", "cuaderno.csv", ".venv")


def copiar_repo(destino):
    """Copia el repositorio a `destino`. evaluar.py y modelo.py ESCRIBEN archivos (resultados.md,
    datos/demo.json, datos/modelo_*.txt, datos/umbral.json): se corren en la copia, nunca en el repo."""
    shutil.copytree(RAIZ, destino, ignore=NO_COPIAR)
    return Path(destino)
