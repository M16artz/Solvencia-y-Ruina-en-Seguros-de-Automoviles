from dataclasses import dataclass
import math
@dataclass(frozen=True)
class ParametrosSimulacion:
    capital_inicial: float
    horizonte_anios: float
    tasa_siniestros: float
    gamma_forma: float
    gamma_escala: float
    def __post_init__(self):
        valores = (self.capital_inicial, self.horizonte_anios, self.tasa_siniestros, self.gamma_forma, self.gamma_escala)
        if not all(math.isfinite(x) for x in valores) or valores[0] < 0 or min(valores[1:]) <= 0 or self.gamma_forma < 1:
            raise ValueError("Parametros actuariales invalidos")
