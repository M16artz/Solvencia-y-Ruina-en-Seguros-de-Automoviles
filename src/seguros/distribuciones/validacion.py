"""Validacion empirica de las distribuciones de Katheryn.

Produce datos serializables para el informe y para las graficas de Miguel:
muestra, malla ``x`` con la densidad teorica, momentos muestrales frente a los
teoricos y, cuando aplica, eficiencia de aceptacion-rechazo.
"""
from __future__ import annotations

import math
import statistics

from seguros.distribuciones.distribucion import Distribucion

_PASOS_MALLA = 200


def _validar_cantidad(cantidad: int) -> int:
    if isinstance(cantidad, bool) or not isinstance(cantidad, int):
        raise ValueError("La cantidad debe ser un entero")
    if cantidad < 2:
        raise ValueError("La cantidad debe ser al menos 2 para estimar la varianza")
    return cantidad


def _validar_valor_muestreado(valor: float) -> float:
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        raise ValueError("La distribucion debe entregar numeros reales")
    numero = float(valor)
    if not math.isfinite(numero):
        raise ValueError("La distribucion entrego un valor no finito")
    return numero


def _malla_densidad(
    distribucion: Distribucion,
    muestra: list[float],
    media_teorica: float,
    desviacion_teorica: float,
) -> tuple[list[float], list[float]]:
    """Malla y densidad teorica en un rango que cubre la masa principal."""
    superior = max(max(muestra), media_teorica + 4.0 * desviacion_teorica)
    if not math.isfinite(superior) or superior <= 0.0:
        superior = max(media_teorica, 1.0)
    paso = superior / (_PASOS_MALLA - 1)
    x = [indice * paso for indice in range(_PASOS_MALLA)]
    densidad = [distribucion.densidad_teorica(valor) for valor in x]
    return x, densidad


def _reporte_eficiencia(
    distribucion: Distribucion, propuestas_antes: int, aceptaciones_antes: int
) -> dict | None:
    propuestas = getattr(distribucion, "propuestas", None)
    aceptaciones = getattr(distribucion, "aceptaciones", None)
    if propuestas is None or aceptaciones is None:
        return None

    delta_propuestas = int(propuestas) - propuestas_antes
    delta_aceptaciones = int(aceptaciones) - aceptaciones_antes
    if delta_propuestas <= 0:
        return None

    eficiencia_empirica = delta_aceptaciones / delta_propuestas
    eficiencia_teorica = getattr(distribucion, "eficiencia_teorica", None)
    relativa = None
    if eficiencia_teorica is not None and eficiencia_teorica > 0.0:
        relativa = eficiencia_empirica / float(eficiencia_teorica)

    return {
        "propuestas": delta_propuestas,
        "aceptaciones": delta_aceptaciones,
        "eficiencia_empirica": eficiencia_empirica,
        "eficiencia_teorica": (
            float(eficiencia_teorica) if eficiencia_teorica is not None else None
        ),
        "eficiencia_relativa": relativa,
    }


def validar_distribucion(
    distribucion: Distribucion, cantidad: int = 10000
) -> dict:
    """Genera ``cantidad`` valores y compara sus momentos con la teoria.

    Devuelve un diccionario serializable con ``muestra``, ``x``, ``densidad`` y
    las metricas de media/varianza ademas del reporte de eficiencia (Gamma).
    """
    cantidad = _validar_cantidad(cantidad)
    if not callable(getattr(distribucion, "densidad_teorica", None)):
        raise TypeError("La distribucion debe implementar densidad_teorica(x)")

    propuestas_antes = int(getattr(distribucion, "propuestas", 0))
    aceptaciones_antes = int(getattr(distribucion, "aceptaciones", 0))

    muestra = [
        _validar_valor_muestreado(distribucion.muestrear())
        for _ in range(cantidad)
    ]

    media_muestral = statistics.fmean(muestra)
    varianza_muestral = statistics.variance(muestra)
    media_teorica = float(distribucion.media_teorica())
    varianza_teorica = float(distribucion.varianza_teorica())
    desviacion_muestral = math.sqrt(varianza_muestral)
    desviacion_teorica = math.sqrt(varianza_teorica)

    error_estandar_media = desviacion_muestral / math.sqrt(cantidad)
    error_estandar_varianza = math.sqrt(2.0) * varianza_muestral / math.sqrt(
        cantidad - 1
    )
    x, densidad = _malla_densidad(
        distribucion, muestra, media_teorica, desviacion_teorica
    )

    return {
        "n": cantidad,
        "muestra": muestra,
        "x": x,
        "densidad": densidad,
        "media_muestral": media_muestral,
        "media_teorica": media_teorica,
        "error_estandar_media": error_estandar_media,
        "error_relativo_media": abs(media_muestral - media_teorica)
        / media_teorica,
        "varianza_muestral": varianza_muestral,
        "varianza_teorica": varianza_teorica,
        "error_estandar_varianza": error_estandar_varianza,
        "error_relativo_varianza": abs(varianza_muestral - varianza_teorica)
        / varianza_teorica,
        "desviacion_estandar_muestral": desviacion_muestral,
        "desviacion_estandar_teorica": desviacion_teorica,
        "eficiencia": _reporte_eficiencia(
            distribucion, propuestas_antes, aceptaciones_antes
        ),
    }
