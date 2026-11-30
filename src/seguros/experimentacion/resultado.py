from dataclasses import dataclass
@dataclass(frozen=True)
class ResultadoExperimento:
    capital_inicial: float
    politica_primas: str
    replicas: int
    cantidad_ruinas: int
    probabilidad_ruina: float
    error_estandar: float
    ic_inferior: float
    ic_superior: float
    media_capital_final: float
    varianza_capital_final: float
    tiempo_medio_ruina: float | None
    capitales_finales: tuple[float, ...] = ()
    convergencia: tuple[tuple[int, float], ...] = ()
@dataclass(frozen=True)
class ResultadoBarrido:
    resultados: tuple[ResultadoExperimento, ...]
    capitales_optimos: dict
    comparacion: dict
