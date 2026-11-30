from dataclasses import dataclass
from seguros.dominio.modelos import ParametrosSimulacion
@dataclass(frozen=True)
class Escenario:
    identificador: str
    parametros: ParametrosSimulacion
    tipo_politica: str
    parametros_politica: dict[str, float]
    replicas: int
    semilla_base: int
