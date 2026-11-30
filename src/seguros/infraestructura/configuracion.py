import json
import math
from pathlib import Path
CLAVES = ('horizonte_anios', 'replicas', 'umbral_ruina', 'nivel_confianza', 'alfa', 'alfa_complementaria', 'muestra_validacion', 'clases_chi', 'semilla_base', 'multiplicador', 'modulo', 'tasa_siniestros', 'gamma_forma', 'gamma_escala', 'tasa_fija', 'coeficiente_a', 'exponente_b', 'capitales', 'continuar_posruina')
def cargar_configuracion(ruta):
    datos = json.loads(Path(ruta).read_text(encoding="utf-8"))
    if not isinstance(datos, dict): raise ValueError("Se esperaba un objeto JSON")
    for clave in CLAVES:
        if clave not in datos or datos[clave] is None: raise ValueError(f"Campo obligatorio: {clave}")
    for clave in CLAVES:
        if clave in ("capitales", "continuar_posruina"): continue
        v = datos[clave]
        if type(v) not in (int,float) or not math.isfinite(v): raise ValueError(f"Numero invalido: {clave}")
    for clave in ("replicas","semilla_base","muestra_validacion","clases_chi","multiplicador","modulo"):
        if type(datos[clave]) is not int: raise ValueError(f"Entero requerido: {clave}")
    if datos["replicas"] < 2 or not 1 <= datos["semilla_base"] < 2147483647: raise ValueError("Replicas o semilla invalidas")
    if datos["multiplicador"] != 48271 or datos["modulo"] != 2147483647: raise ValueError("LCG fuera del contrato")
    if datos["gamma_forma"] < 1 or min(datos[k] for k in ("gamma_escala","tasa_siniestros","horizonte_anios","coeficiente_a")) <= 0: raise ValueError("Parametros positivos requeridos y k >= 1")
    if datos["exponente_b"] >= 0 or datos["tasa_fija"] <= datos["tasa_siniestros"]*datos["gamma_forma"]*datos["gamma_escala"]: raise ValueError("Politica de primas invalida")
    for k in ("alfa","alfa_complementaria","umbral_ruina","nivel_confianza"):
        if not 0 < datos[k] < 1: raise ValueError(f"Probabilidad invalida: {k}")
    if datos["muestra_validacion"] < 5*datos["clases_chi"] or datos["clases_chi"] < 2: raise ValueError("Muestra chi cuadrado insuficiente")
    u=datos["capitales"]
    if not isinstance(u,list) or not u or any(type(x) not in (int,float) or not math.isfinite(x) or x<0 for x in u) or u != sorted(set(u)): raise ValueError("Malla invalida")
    if datos["continuar_posruina"] is not True: raise ValueError("Convencion posruina obligatoria")
    return datos
