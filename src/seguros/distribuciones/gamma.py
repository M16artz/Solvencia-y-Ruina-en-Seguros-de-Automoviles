"""Distribucion Gamma por aceptacion-rechazo con envolvente exponencial.

Se estandariza la escala a ``theta = 1`` y se muestrea ``Y ~ Gamma(k, 1)`` con
una propuesta ``Exp(media k)``. Al final se devuelve ``X = theta * Y``.

La constante de acotacion optima es

    M = k**k * exp(-(k - 1)) / Gamma(k)

y la eficiencia teorica de aceptacion es ``1 / M``. La envolvente exponencial
simple exige ``k >= 1``; para ``k < 1`` la densidad objetivo no es acotada en
cero y se lanza ``ValueError``.

Se cuentan las propuestas y aceptaciones para reportar la eficiencia empirica
frente a la teorica, tal como pide la guia del modulo.
"""
from __future__ import annotations

import math

from seguros.aleatoriedad.generador import GeneradorAleatorio


def _validar_forma(forma_k: float) -> float:
    if isinstance(forma_k, bool) or not isinstance(forma_k, (int, float)):
        raise ValueError("La forma k debe ser un numero real")
    valor = float(forma_k)
    if not math.isfinite(valor) or valor < 1.0:
        raise ValueError("La forma k debe ser finita y mayor o igual que 1")
    return valor


def _validar_escala(escala_theta: float) -> float:
    if isinstance(escala_theta, bool) or not isinstance(escala_theta, (int, float)):
        raise ValueError("La escala theta debe ser un numero real")
    valor = float(escala_theta)
    if not math.isfinite(valor) or valor <= 0.0:
        raise ValueError("La escala theta debe ser finita y mayor que cero")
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


class DistribucionGamma:
    """``Gamma(forma_k, escala_theta)`` con ``k >= 1`` y ``theta > 0``."""

    def __init__(
        self, forma_k: float, escala_theta: float, generador: GeneradorAleatorio
    ) -> None:
        self.forma_k = _validar_forma(forma_k)
        self.escala_theta = _validar_escala(escala_theta)
        self.generador = generador
        self._propuestas = 0
        self._aceptaciones = 0
        self._constante_m = self._calcular_constante_m(self.forma_k)

    @staticmethod
    def _calcular_constante_m(forma_k: float) -> float:
        """``M = k**k * exp(-(k - 1)) / Gamma(k)`` calculada en escala log."""
        log_m = forma_k * math.log(forma_k) - (forma_k - 1.0) - math.lgamma(forma_k)
        return math.exp(log_m)

    @property
    def propuestas(self) -> int:
        return self._propuestas

    @property
    def aceptaciones(self) -> int:
        return self._aceptaciones

    @property
    def constante_m(self) -> float:
        return self._constante_m

    @property
    def eficiencia_teorica(self) -> float:
        return 1.0 / self._constante_m

    @property
    def eficiencia_empirica(self) -> float:
        if self._propuestas == 0:
            return 0.0
        return self._aceptaciones / self._propuestas

    def muestrear(self) -> float:
        k = self.forma_k
        while True:
            self._propuestas += 1
            # Propuesta estandarizada: Exp(media k) = -k * ln(U).
            propuesta = -k * math.log(_uniforme_abierto(self.generador))
            if k == 1.0:
                # La densidad Gamma(1, 1) coincide con Exp(1): ratio = 1.
                self._aceptaciones += 1
                return propuesta * self.escala_theta
            # log(f(y) / (M * g(y))) con f la densidad Gamma(k, 1) y
            # g(y) = (1/k) * exp(-y/k). El maximo vale 0 en y = k.
            log_ratio = (
                (k - 1.0) * math.log(propuesta / k)
                - propuesta * (1.0 - 1.0 / k)
                + (k - 1.0)
            )
            # Criterio de aceptacion: V <= ratio, con V ~ Uniforme(0, 1).
            if math.log(_uniforme_abierto(self.generador)) <= log_ratio:
                self._aceptaciones += 1
                return propuesta * self.escala_theta

    def media_teorica(self) -> float:
        return self.forma_k * self.escala_theta

    def varianza_teorica(self) -> float:
        return self.forma_k * self.escala_theta**2

    def densidad_teorica(self, x: float) -> float:
        """Densidad evaluada en ``x``; devuelve 0 fuera del soporte."""
        if not isinstance(x, (int, float)) or isinstance(x, bool):
            raise ValueError("x debe ser un numero real")
        valor = float(x)
        if not math.isfinite(valor) or valor < 0.0:
            return 0.0
        if valor == 0.0:
            return 1.0 / self.escala_theta if self.forma_k == 1.0 else 0.0
        log_densidad = (
            (self.forma_k - 1.0) * math.log(valor)
            - valor / self.escala_theta
            - math.lgamma(self.forma_k)
            - self.forma_k * math.log(self.escala_theta)
        )
        return math.exp(log_densidad)
