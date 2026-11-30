import csv, json, subprocess
from datetime import datetime, timezone
from dataclasses import asdict, is_dataclass
from pathlib import Path

def normalizar(x):
    if is_dataclass(x): return normalizar(asdict(x))
    if isinstance(x, dict): return {k:normalizar(v) for k,v in x.items()}
    if isinstance(x,(tuple,list)): return [normalizar(v) for v in x]
    if hasattr(x,"tolist"): return normalizar(x.tolist())
    return x

def metadatos(config):
    try: commit=subprocess.check_output(["git","rev-parse","HEAD"],stderr=subprocess.DEVNULL,text=True).strip()
    except (OSError,subprocess.CalledProcessError): commit=None
    return dict(fecha=datetime.now(timezone.utc).isoformat(),commit=commit,semilla=config["semilla_base"],parametros=config)

def guardar_json(ruta, datos):
    ruta=Path(ruta); ruta.parent.mkdir(parents=True,exist_ok=True)
    ruta.write_text(json.dumps(normalizar(datos),ensure_ascii=False,indent=2,allow_nan=False),encoding="utf-8")

def guardar_csv(ruta, filas):
    ruta=Path(ruta); ruta.parent.mkdir(parents=True,exist_ok=True)
    filas=[{k:v for k,v in normalizar(f).items() if not isinstance(v,(dict,list))} for f in filas]
    if not filas: raise ValueError("No hay filas")
    with ruta.open("w",encoding="utf-8",newline="") as archivo:
        w=csv.DictWriter(archivo,fieldnames=list(filas[0])); w.writeheader(); w.writerows(filas)
