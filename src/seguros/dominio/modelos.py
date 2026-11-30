from dataclasses import dataclass
import math


@dataclass(frozen=True)
class ParametrosSimulacion:
    capital_inicial: float
    horizonte_anios: float
    tasa_siniestros: float
    gamma_forma: float
    gamma_escala: float

    def __post_init__(self) -> None:
        valores = (
            self.capital_inicial,
            self.horizonte_anios,
            self.tasa_siniestros,
            self.gamma_forma,
            self.gamma_escala,
        )
        try:
            validos = all(math.isfinite(x) for x in valores)
        except TypeError as exc:
            raise ValueError("Parametros actuariales invalidos") from exc
        if not validos or valores[0] < 0 or min(valores[1:]) <= 0 or self.gamma_forma < 1:
            raise ValueError("Parametros actuariales invalidos")


def prima_pura(parametros: ParametrosSimulacion) -> float:
    return parametros.tasa_siniestros * parametros.gamma_forma * parametros.gamma_escala


def carga_seguridad_positiva(parametros: ParametrosSimulacion, tasa: float) -> bool:
    return tasa > prima_pura(parametros)


def hay_ruina(reserva: float) -> bool:
    return reserva < 0
