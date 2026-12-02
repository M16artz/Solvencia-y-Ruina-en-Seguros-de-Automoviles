import math
from typing import Protocol

from seguros.dominio.modelos import ParametrosSimulacion, carga_seguridad_positiva


class PoliticaPrimas(Protocol):
    def calcular_tasa(self, reserva: float, anio: int) -> float: ...


class PoliticaPrimaFija:
    def __init__(self, tasa_fija: float) -> None:
        if not math.isfinite(tasa_fija) or tasa_fija <= 0:
            raise ValueError("La tasa fija debe ser positiva")
        self.tasa_fija = tasa_fija

    def calcular_tasa(self, reserva: float, anio: int) -> float:
        return self.tasa_fija

    def carga_seguridad_positiva(self, parametros: ParametrosSimulacion) -> bool:
        return carga_seguridad_positiva(parametros, self.tasa_fija)


class PoliticaPrimaVariable:
    def __init__(self, coeficiente_a: float, exponente_b: float, prima_pura: float) -> None:
        if (
            not all(math.isfinite(x) for x in (coeficiente_a, exponente_b, prima_pura))
            or coeficiente_a <= 0
            or prima_pura <= 0
        ):
            raise ValueError("Parametros de politica invalidos")
        self.coeficiente_a = coeficiente_a
        self.exponente_b = exponente_b
        self.prima_pura = prima_pura

    def calcular_tasa(self, reserva: float, anio: int) -> float:
        if not math.isfinite(reserva) or reserva <= 0:
            return 2.0 * self.prima_pura
        recargo = min(self.coeficiente_a * reserva ** self.exponente_b, 1.0)
        return (1.0 + recargo) * self.prima_pura
