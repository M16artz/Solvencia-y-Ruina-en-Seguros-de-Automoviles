from dataclasses import dataclass
@dataclass(frozen=True)
class PuntoTrayectoria:
    tiempo: float
    reserva: float
    evento: str
    tasa_prima: float
@dataclass(frozen=True)
class ResultadoReplica:
    hubo_ruina: bool
    tiempo_ruina: float | None
    capital_final: float
    capital_minimo: float
    cantidad_siniestros: int
    monto_total_siniestros: float
    total_primas: float
    trayectoria: tuple[PuntoTrayectoria, ...] = ()
