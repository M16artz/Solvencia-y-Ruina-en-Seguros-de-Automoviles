from typing import Protocol
class PoliticaPrimas(Protocol):
    def calcular_tasa(self, reserva: float, anio: int) -> float: ...
# Emilio agrega PoliticaPrimaFija y PoliticaPrimaVariable aquí.
