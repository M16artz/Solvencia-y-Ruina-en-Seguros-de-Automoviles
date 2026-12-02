"""Distribucion exponencial muestreada por transformada inversa.

Para ``U ~ Uniforme(0, 1)`` se usa ``T = -ln(U) / lambda``. El LCG de Juan
entrega valores estrictamente dentro de ``(0, 1)``, por lo que el logaritmo
siempre esta definido.
"""
from __future__ import annotations

import math

from seguros.aleatoriedad.generador import GeneradorAleatorio


def _validar_tasa(tasa_lambda: float) -> float:
    if isinstance(tasa_lambda, bool) or not isinstance(tasa_lambda, (int, float)):
        raise ValueError("La tasa lambda debe ser un numero real")
    valor = float(tasa_lambda)
    if not math.isfinite(valor) or valor <= 0.0:
        raise ValueError("La tasa lambda debe ser finita y mayor que cero")
    return valor


def _uniforme_abierto(generador: GeneradorAleatorio) -> float:
    """Lee un uniforme y exige ``0 < U < 1`` (dominio de la inversa)."""
    valor = generador.siguiente()
    if not isinstance(valor, (int, float)) or isinstance(valor, bool):
        raise ValueError("El generador debe entregar numeros reales")
    numero = float(valor)
    if not math.isfinite(numero) or not 0.0 < numero < 1.0:
        raise ValueError("El generador debe entregar valores estrictamente en (0, 1)")
    return numero


class DistribucionExponencial:
    """``Exponencial(lambda)`` con ``lambda = tasa_lambda``."""

    def __init__(self, tasa_lambda: float, generador: GeneradorAleatorio) -> None:
        self.tasa_lambda = _validar_tasa(tasa_lambda)
        self.generador = generador

    def muestrear(self) -> float:
        return -math.log(_uniforme_abierto(self.generador)) / self.tasa_lambda

    def media_teorica(self) -> float:
        return 1.0 / self.tasa_lambda

    def varianza_teorica(self) -> float:
        return 1.0 / (self.tasa_lambda**2)

    def densidad_teorica(self, x: float) -> float:
        """Densidad evaluada en ``x``; devuelve 0 fuera del soporte."""
        if not isinstance(x, (int, float)) or isinstance(x, bool):
            raise ValueError("x debe ser un numero real")
        valor = float(x)
        if not math.isfinite(valor) or valor < 0.0:
            return 0.0
        return self.tasa_lambda * math.exp(-self.tasa_lambda * valor)
