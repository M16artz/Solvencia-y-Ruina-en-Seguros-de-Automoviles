import csv, json, subprocess
import platform
import hashlib
import math
from numbers import Integral, Real
from importlib.metadata import PackageNotFoundError, version
from datetime import datetime, timezone
from dataclasses import asdict, is_dataclass
from pathlib import Path

def normalizar(x):
    """Convierte DTO y tipos numericos (incluido NumPy) sin perder los nulos."""
    if is_dataclass(x) and not isinstance(x, type):
        return normalizar(asdict(x))
    if isinstance(x, dict):
        return {k: normalizar(v) for k, v in x.items()}
    if isinstance(x, (tuple, list)):
        return [normalizar(v) for v in x]
    if hasattr(x, "tolist"):
        return normalizar(x.tolist())
    if isinstance(x, bool):
        return x
    if isinstance(x, Integral):
        return int(x)
    if isinstance(x, Real):
        if not math.isfinite(x):
            raise ValueError("No se pueden exportar numeros no finitos")
        return float(x)
    return x

def metadatos(config, *, configuracion=None, tipo_ejecucion="piloto"):
    if tipo_ejecucion not in ("piloto", "oficial", "exploratoria"):
        raise ValueError("Tipo de ejecucion invalido")
    parametros = normalizar(config)
    huella = hashlib.sha256(json.dumps(
        parametros, sort_keys=True, allow_nan=False,
    ).encode("utf-8")).hexdigest()
    raiz = Path(__file__).resolve().parents[3]
    try:
        commit = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=raiz,
            stderr=subprocess.DEVNULL, text=True, timeout=5,
        ).strip()
        estado = subprocess.check_output(
            ["git", "status", "--porcelain"], cwd=raiz,
            stderr=subprocess.DEVNULL, text=True, timeout=5,
        ).strip()
        cambios_locales = bool(estado)
    except (OSError, subprocess.SubprocessError):
        commit, cambios_locales = None, None
    versiones = {}
    for nombre in ("numpy", "scipy", "matplotlib", "pandas"):
        try:
            versiones[nombre] = version(nombre)
        except PackageNotFoundError:
            versiones[nombre] = None
    return dict(
        fecha=datetime.now(timezone.utc).isoformat(), commit=commit,
        cambios_locales=cambios_locales, semilla=config["semilla_base"],
        parametros=parametros, replicas=config.get("replicas"),
        tipo_ejecucion=tipo_ejecucion,
        configuracion=dict(ruta=str(Path(configuracion).resolve()) if configuracion else None,
                           origen="archivo" if configuracion else "memoria",
                           sha256_parametros=huella),
        python=platform.python_version(), dependencias=versiones,
    )

def guardar_json(ruta, datos):
    contenido = json.dumps(normalizar(datos), ensure_ascii=False, indent=2, allow_nan=False)
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(contenido, encoding="utf-8")

def guardar_csv(ruta, filas):
    filas = [normalizar(fila) for fila in filas]
    if not filas:
        raise ValueError("No hay filas para exportar a CSV")
    if any(not isinstance(fila, dict) or not fila for fila in filas):
        raise ValueError("Cada fila CSV debe ser un objeto con columnas")
    filas = [{clave: json.dumps(valor, ensure_ascii=False, allow_nan=False)
              if isinstance(valor, (dict, list)) else valor
              for clave, valor in fila.items()} for fila in filas]
    columnas = list(dict.fromkeys(clave for fila in filas for clave in fila))
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with ruta.open("w",encoding="utf-8",newline="") as archivo:
        w=csv.DictWriter(archivo,fieldnames=columnas); w.writeheader(); w.writerows(filas)
