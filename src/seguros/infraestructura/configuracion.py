import json
import math
from pathlib import Path
CLAVES = ('horizonte_anios', 'replicas', 'umbral_ruina', 'nivel_confianza', 'alfa', 'alfa_complementaria', 'muestra_validacion', 'clases_chi', 'semilla_base', 'multiplicador', 'modulo', 'tasa_siniestros', 'gamma_forma', 'gamma_escala', 'tasa_fija', 'coeficiente_a', 'exponente_b', 'capitales', 'continuar_posruina')
def validar_configuracion(datos):
    if not isinstance(datos, dict): raise ValueError("Se esperaba un objeto JSON")
    for clave in CLAVES:
        if clave not in datos or datos[clave] is None: raise ValueError(f"Campo obligatorio: {clave}")
    for clave in CLAVES:
        if clave in ("capitales", "continuar_posruina"): continue
        v = datos[clave]
        if type(v) not in (int,float) or not math.isfinite(v): raise ValueError(f"Numero invalido: {clave}")
    for clave in ("replicas","semilla_base","muestra_validacion","clases_chi","multiplicador","modulo"):
        if type(datos[clave]) is not int: raise ValueError(f"Entero requerido: {clave}")
    if datos["replicas"] < 2:
        raise ValueError("replicas debe ser al menos 2")
    if not 1 <= datos["semilla_base"] < 2147483647:
        raise ValueError("semilla_base debe estar en [1, 2147483646]")
    if datos["multiplicador"] != 48271 or datos["modulo"] != 2147483647: raise ValueError("LCG fuera del contrato")
    if datos["gamma_forma"] < 1:
        raise ValueError("gamma_forma debe ser >= 1")
    for clave in ("gamma_escala", "tasa_siniestros", "horizonte_anios", "coeficiente_a"):
        if datos[clave] <= 0:
            raise ValueError(f"{clave} debe ser positivo")
    if datos["exponente_b"] >= 0:
        raise ValueError("exponente_b debe ser negativo")
    from seguros.dominio.modelos import ParametrosSimulacion, prima_pura

    parametros = ParametrosSimulacion(0, datos["horizonte_anios"], datos["tasa_siniestros"],
                                     datos["gamma_forma"], datos["gamma_escala"])
    if datos["tasa_fija"] <= prima_pura(parametros):
        raise ValueError("tasa_fija debe superar la prima pura")
    for k in ("alfa","alfa_complementaria","umbral_ruina","nivel_confianza"):
        if not 0 < datos[k] < 1: raise ValueError(f"Probabilidad invalida: {k}")
    if datos["muestra_validacion"] < 5*datos["clases_chi"] or datos["clases_chi"] < 2: raise ValueError("Muestra chi cuadrado insuficiente")
    u=datos["capitales"]
    if not isinstance(u,list) or not u or any(type(x) not in (int,float) or not math.isfinite(x) or x<0 for x in u) or u != sorted(set(u)): raise ValueError("Malla invalida")
    if datos["continuar_posruina"] is not True: raise ValueError("Convencion posruina obligatoria")
    from seguros.aleatoriedad.semillas import PresupuestoSemillas
    from seguros.experimentacion.barrido import UNIFORMES_POR_REPLICA

    # Comprobar la reserva de bloques antes de iniciar una corrida costosa.
    presupuesto = datos.get("uniformes_por_replica", UNIFORMES_POR_REPLICA)
    PresupuestoSemillas(len(u), datos["replicas"], presupuesto)
    return datos


def cargar_configuracion(ruta):
    try:
        datos = json.loads(Path(ruta).read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"JSON invalido en {ruta}, linea {exc.lineno}: {exc.msg}") from exc
    return validar_configuracion(datos)


def guardar_configuracion(ruta, datos):
    validar_configuracion(datos)
    contenido = json.dumps(datos, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    destino = Path(ruta)
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(contenido, encoding="utf-8")
    return datos
