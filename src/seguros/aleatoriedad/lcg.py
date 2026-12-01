"""Generador congruencial lineal multiplicativo de Park & Miller.

Recurrencia: ``z[n+1] = (48271 * z[n]) mod 2147483647``
Salida: ``U[n+1] = z[n+1] / 2147483647``.

El modulo es primo y el multiplicador una raiz primitiva, por lo que toda
semilla valida en ``[1, 2147483646]`` recorre el periodo completo ``m - 1``.
"""
from __future__ import annotations

MULTIPLICADOR = 48271
MODULO = 2147483647
PERIODO = MODULO - 1


def _validar_entero(valor: int, nombre: str) -> int:
    if isinstance(valor, bool) or not isinstance(valor, int):
        raise ValueError(f"{nombre} debe ser un entero")
    return valor


def validar_semilla(semilla: int) -> int:
    """Devuelve la semilla si es un entero valido en ``[1, 2147483646]``."""
    _validar_entero(semilla, "La semilla")
    if not 1 <= semilla <= PERIODO:
        raise ValueError(
            f"La semilla debe estar en [1, {PERIODO}], recibido {semilla}"
        )
    return semilla


def salto_adelante(estado: int, pasos: int) -> int:
    """Avanza ``pasos`` transiciones usando exponenciacion modular.

    ``estado`` es un estado interno no nulo del LCG (``1 <= estado <= m - 1``).
    Devuelve ``(a ** pasos * estado) mod m`` sin iterar paso a paso.
    """
    _validar_entero(estado, "El estado")
    if not 1 <= estado <= PERIODO:
        raise ValueError(
            f"El estado debe estar en [1, {PERIODO}], recibido {estado}"
        )
    _validar_entero(pasos, "El numero de pasos")
    if pasos < 0:
        raise ValueError("El numero de pasos no puede ser negativo")
    return (pow(MULTIPLICADOR, pasos, MODULO) * estado) % MODULO


class LCG:
    """Generador Park & Miller compatible con ``GeneradorAleatorio``."""

    def __init__(self, semilla: int) -> None:
        self._semilla = validar_semilla(semilla)
        self._estado = self._semilla
        self._consumidos = 0

    @property
    def semilla(self) -> int:
        return self._semilla

    @property
    def estado(self) -> int:
        return self._estado

    @property
    def consumidos(self) -> int:
        """Cantidad de uniformes entregados o saltados desde la semilla."""
        return self._consumidos

    def siguiente(self) -> float:
        self._estado = (MULTIPLICADOR * self._estado) % MODULO
        self._consumidos += 1
        return self._estado / MODULO

    def generar(self, cantidad: int) -> list[float]:
        _validar_entero(cantidad, "La cantidad")
        if cantidad < 0:
            raise ValueError("La cantidad no puede ser negativa")
        return [self.siguiente() for _ in range(cantidad)]

    def saltar(self, pasos: int) -> None:
        """Avanza ``pasos`` valores del flujo actual mediante salto modular."""
        _validar_entero(pasos, "El numero de pasos")
        if pasos < 0:
            raise ValueError("El numero de pasos no puede ser negativo")
        self._estado = salto_adelante(self._estado, pasos)
        self._consumidos += pasos
