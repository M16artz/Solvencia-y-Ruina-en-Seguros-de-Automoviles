"""Asignacion reproducible de semillas y subflujos del LCG.

Cada combinacion ``(indice_escenario, indice_replica)`` recibe un bloque de
``uniformes_por_replica`` valores consecutivos y disjuntos del mismo flujo
Park & Miller derivado de ``semilla_base``. El desplazamiento se calcula con
exponenciacion modular (sin generar los valores intermedios).

``uniformes_por_replica`` debe ser una cota superior conservadora acordada con
el responsable de Monte Carlo; este modulo no fija un presupuesto oficial.

Para comparaciones con numeros aleatorios comunes entre escenarios emparejados
se puede reutilizar deliberadamente el mismo indice de flujo; esa decision debe
documentarse de forma explicita y nunca ocurre de manera implicita.
"""
from __future__ import annotations

from dataclasses import dataclass

from seguros.aleatoriedad.lcg import (
    MODULO,
    MULTIPLICADOR,
    PERIODO,
    LCG,
    salto_adelante,
    validar_semilla,
)


def _entero_positivo(valor: int, nombre: str) -> int:
    if isinstance(valor, bool) or not isinstance(valor, int):
        raise ValueError(f"{nombre} debe ser un entero")
    if valor <= 0:
        raise ValueError(f"{nombre} debe ser mayor que cero")
    return valor


def _entero_en_rango(valor: int, limite: int, nombre: str) -> int:
    if isinstance(valor, bool) or not isinstance(valor, int):
        raise ValueError(f"{nombre} debe ser un entero")
    if not 0 <= valor < limite:
        raise ValueError(f"{nombre} debe estar en [0, {limite - 1}], recibido {valor}")
    return valor


@dataclass(frozen=True)
class PresupuestoSemillas:
    """Presupuesto de uniformes para toda la malla de escenarios y replicas."""

    cantidad_escenarios: int
    replicas_por_escenario: int
    uniformes_por_replica: int

    def __post_init__(self) -> None:
        _entero_positivo(self.cantidad_escenarios, "cantidad_escenarios")
        _entero_positivo(self.replicas_por_escenario, "replicas_por_escenario")
        _entero_positivo(self.uniformes_por_replica, "uniformes_por_replica")
        if self.consumo_maximo > PERIODO:
            raise ValueError(
                "El presupuesto solicitado ("
                f"{self.consumo_maximo}) supera el periodo disponible ({PERIODO})"
            )

    @property
    def total_subflujos(self) -> int:
        return self.cantidad_escenarios * self.replicas_por_escenario

    @property
    def consumo_maximo(self) -> int:
        return self.total_subflujos * self.uniformes_por_replica

    @property
    def periodo_disponible(self) -> int:
        return PERIODO

    @property
    def periodo_restante(self) -> int:
        return PERIODO - self.consumo_maximo

    @property
    def fraccion_utilizada(self) -> float:
        return self.consumo_maximo / PERIODO

    def resumen(self) -> dict[str, float | int]:
        """Datos serializables para coordinar el presupuesto con Monte Carlo."""
        return {
            "cantidad_escenarios": self.cantidad_escenarios,
            "replicas_por_escenario": self.replicas_por_escenario,
            "uniformes_por_replica": self.uniformes_por_replica,
            "total_subflujos": self.total_subflujos,
            "consumo_maximo": self.consumo_maximo,
            "periodo_disponible": self.periodo_disponible,
            "periodo_restante": self.periodo_restante,
            "fraccion_utilizada": self.fraccion_utilizada,
        }


def semilla_subflujo(
    semilla_base: int,
    indice_escenario: int,
    indice_replica: int,
    presupuesto: PresupuestoSemillas,
) -> int:
    """Semilla inicial determinista del subflujo para (escenario, replica)."""
    validar_semilla(semilla_base)
    if not isinstance(presupuesto, PresupuestoSemillas):
        raise ValueError("presupuesto debe ser una instancia de PresupuestoSemillas")
    _entero_en_rango(
        indice_escenario, presupuesto.cantidad_escenarios, "indice_escenario"
    )
    _entero_en_rango(
        indice_replica, presupuesto.replicas_por_escenario, "indice_replica"
    )
    posicion = (
        indice_escenario * presupuesto.replicas_por_escenario + indice_replica
    ) * presupuesto.uniformes_por_replica
    return salto_adelante(semilla_base, posicion)


class GeneradorSubflujo:
    """Generador acotado a un bloque reservado, compatible con el protocolo."""

    def __init__(self, generador: LCG, limite: int) -> None:
        if not isinstance(generador, LCG):
            raise ValueError("generador debe ser una instancia de LCG")
        limite_validado = _entero_positivo(limite, "limite")
        if limite_validado > PERIODO:
            raise ValueError(
                f"El limite no puede superar el periodo disponible ({PERIODO})"
            )
        if generador.consumidos != 0:
            raise ValueError(
                "El generador ya consumio valores; el subflujo requiere un LCG intacto"
            )
        self._generador = generador
        self._limite = limite_validado
        self._consumidos = 0

    @property
    def limite(self) -> int:
        return self._limite

    @property
    def consumidos(self) -> int:
        return self._consumidos

    @property
    def restantes(self) -> int:
        return self._limite - self._consumidos

    @property
    def agotado(self) -> bool:
        return self._consumidos >= self._limite

    def siguiente(self) -> float:
        if self._consumidos + 1 > self._limite:
            raise ValueError(
                "Subflujo agotado: no quedan uniformes reservados en el bloque"
            )
        valor = self._generador.siguiente()
        self._consumidos += 1
        return valor

    def generar(self, cantidad: int) -> list[float]:
        if isinstance(cantidad, bool) or not isinstance(cantidad, int):
            raise ValueError("La cantidad debe ser un entero")
        if cantidad < 0:
            raise ValueError("La cantidad no puede ser negativa")
        if self._consumidos + cantidad > self._limite:
            raise ValueError(
                "Subflujo agotado: la solicitud excede los uniformes reservados"
            )
        valores = [self._generador.siguiente() for _ in range(cantidad)]
        self._consumidos += cantidad
        return valores


def crear_subflujo(
    semilla_base: int,
    indice_escenario: int,
    indice_replica: int,
    presupuesto: PresupuestoSemillas,
) -> GeneradorSubflujo:
    """Crea el generador acotado del subflujo indicado."""
    semilla = semilla_subflujo(
        semilla_base, indice_escenario, indice_replica, presupuesto
    )
    return GeneradorSubflujo(LCG(semilla), presupuesto.uniformes_por_replica)


__all__ = [
    "MODULO",
    "MULTIPLICADOR",
    "PERIODO",
    "GeneradorSubflujo",
    "PresupuestoSemillas",
    "crear_subflujo",
    "semilla_subflujo",
]
