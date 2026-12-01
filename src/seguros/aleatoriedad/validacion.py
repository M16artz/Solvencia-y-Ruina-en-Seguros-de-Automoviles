"""Pruebas estadisticas de uniformidad e independencia para el LCG.

Se aplican tres contrastes sobre una muestra de uniformes:

1. Chi-cuadrado de Pearson con clases equiprobables en ``[0, 1]``.
2. Kolmogorov-Smirnov de una muestra frente a ``Uniforme(0, 1)``.
3. Corridas arriba/abajo de la media muestral (independencia).

Decisiones metodologicas:

* Chi-cuadrado exige al menos 5 observaciones esperadas por clase para que la
  aproximacion asintotica sea razonable.
* La prueba de corridas excluye los valores exactamente iguales a la media
  (empates) y usa la aproximacion normal bilateral con correccion por
  continuidad. Si tras excluir empates no hay valores a ambos lados de la
  media, la prueba no es aplicable y se informa con ``ValueError``.
* Se rechaza ``H0`` cuando ``p_valor < alfa``; en caso contrario no se rechaza.
"""
from __future__ import annotations

import math
import numbers
from dataclasses import dataclass

from scipy import stats

NO_RECHAZA = "No se rechaza H0"
RECHAZA = "Se rechaza H0"


@dataclass(frozen=True)
class ResultadoPrueba:
    nombre: str
    estadistico: float
    p_valor: float
    alfa: float
    decision: str


def _validar_alfa(alfa: float) -> float:
    if isinstance(alfa, bool) or not isinstance(alfa, numbers.Real):
        raise ValueError("alfa debe ser un numero real en (0, 1)")
    valor = float(alfa)
    if not math.isfinite(valor) or not 0.0 < valor < 1.0:
        raise ValueError("alfa debe estar en (0, 1)")
    return valor


def _validar_clases(clases: int) -> int:
    if isinstance(clases, bool) or not isinstance(clases, int):
        raise ValueError("clases debe ser un entero")
    if clases < 2:
        raise ValueError("clases debe ser al menos 2")
    return clases


def _validar_muestra(muestra) -> list[float]:
    if muestra is None:
        raise ValueError("La muestra no puede ser nula")
    try:
        valores = list(muestra)
    except TypeError as exc:
        raise ValueError("La muestra debe ser un iterable de numeros") from exc
    if not valores:
        raise ValueError("La muestra no puede estar vacia")
    limpios: list[float] = []
    for valor in valores:
        if isinstance(valor, bool) or not isinstance(valor, numbers.Real):
            raise ValueError("La muestra solo admite numeros reales")
        numero = float(valor)
        if not math.isfinite(numero) or not 0.0 <= numero <= 1.0:
            raise ValueError("Todos los valores deben ser finitos y estar en [0, 1]")
        limpios.append(numero)
    return limpios


def _decision(p_valor: float, alfa: float) -> str:
    return RECHAZA if p_valor < alfa else NO_RECHAZA


def prueba_chi_cuadrado(
    muestra, alfa: float = 0.05, clases: int = 20
) -> ResultadoPrueba:
    alfa = _validar_alfa(alfa)
    clases = _validar_clases(clases)
    valores = _validar_muestra(muestra)
    esperada = len(valores) / clases
    if esperada < 5:
        raise ValueError(
            "Chi-cuadrado requiere al menos 5 observaciones esperadas por clase"
        )
    observadas = [0] * clases
    for valor in valores:
        indice = int(valor * clases)
        if indice >= clases:
            indice = clases - 1
        observadas[indice] += 1
    estadistico = sum((obs - esperada) ** 2 / esperada for obs in observadas)
    gl = clases - 1
    p_valor = float(stats.chi2.sf(estadistico, gl))
    return ResultadoPrueba(
        "Chi-cuadrado", float(estadistico), p_valor, alfa, _decision(p_valor, alfa)
    )


def prueba_kolmogorov_smirnov(muestra, alfa: float = 0.05) -> ResultadoPrueba:
    alfa = _validar_alfa(alfa)
    valores = _validar_muestra(muestra)
    resultado = stats.kstest(valores, "uniform")
    estadistico = float(resultado.statistic)
    p_valor = float(resultado.pvalue)
    return ResultadoPrueba(
        "Kolmogorov-Smirnov",
        estadistico,
        p_valor,
        alfa,
        _decision(p_valor, alfa),
    )


def prueba_corridas(muestra, alfa: float = 0.05) -> ResultadoPrueba:
    alfa = _validar_alfa(alfa)
    valores = _validar_muestra(muestra)
    media = sum(valores) / len(valores)
    signos: list[int] = []
    for valor in valores:
        if valor > media:
            signos.append(1)
        elif valor < media:
            signos.append(0)
        # Empates (valor == media) se excluyen de la secuencia de corridas.
    n = len(signos)
    n1 = sum(signos)
    n2 = n - n1
    if n1 < 1 or n2 < 1:
        raise ValueError(
            "La prueba de corridas no es aplicable: se necesitan valores a ambos "
            "lados de la media"
        )
    corridas = 1 + sum(1 for i in range(1, n) if signos[i] != signos[i - 1])
    media_corridas = 2 * n1 * n2 / (n1 + n2) + 1
    varianza = (
        2
        * n1
        * n2
        * (2 * n1 * n2 - n1 - n2)
        / ((n1 + n2) ** 2 * (n1 + n2 - 1))
    )
    if varianza <= 0:
        raise ValueError("La prueba de corridas no es aplicable con esta muestra")
    if corridas > media_corridas:
        ajuste = -0.5
    elif corridas < media_corridas:
        ajuste = 0.5
    else:
        ajuste = 0.0
    estadistico = (corridas - media_corridas + ajuste) / math.sqrt(varianza)
    p_valor = float(2 * stats.norm.sf(abs(estadistico)))
    return ResultadoPrueba(
        "Corridas", float(estadistico), p_valor, alfa, _decision(p_valor, alfa)
    )


def validar_lcg(muestra, alfa: float = 0.05, clases: int = 20) -> list[ResultadoPrueba]:
    """Ejecuta las tres pruebas sobre la muestra y devuelve los resultados."""
    alfa = _validar_alfa(alfa)
    clases = _validar_clases(clases)
    valores = _validar_muestra(muestra)
    return [
        prueba_chi_cuadrado(valores, alfa=alfa, clases=clases),
        prueba_kolmogorov_smirnov(valores, alfa=alfa),
        prueba_corridas(valores, alfa=alfa),
    ]


__all__ = [
    "NO_RECHAZA",
    "RECHAZA",
    "ResultadoPrueba",
    "prueba_chi_cuadrado",
    "prueba_corridas",
    "prueba_kolmogorov_smirnov",
    "validar_lcg",
]
