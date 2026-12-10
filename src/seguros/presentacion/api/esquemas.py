"""Contratos HTTP; las entidades científicas existentes se conservan."""
from typing import Annotated, Generic, TypeVar, Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator
from seguros.aleatoriedad.validacion import ResultadoPrueba
from seguros.simulacion.resultado import ResultadoReplica
from seguros.experimentacion.resultado import ResultadoExperimento

class Contrato(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

class ErrorHTTP(Contrato):
    estado: Literal["error", "pendiente", "no_disponible", "no_encontrado", "ocupado"]
    mensaje: str
    detalles: list[str] = []

class Semilla(Contrato):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False, strict=True)
    semilla: int = Field(default=12345, ge=1, le=2147483646, strict=True)

class SecuenciaSolicitud(Semilla):
    cantidad: int = Field(default=100, ge=1, le=2000, strict=True)
    desplazamiento: int = Field(default=0, ge=0, le=100000, strict=True)

class ValidacionSolicitud(Semilla):
    cantidad: int = Field(default=1000, ge=100, le=10000, strict=True)
    alfa: float = Field(default=0.05, gt=0, lt=1)

class DistribucionSolicitud(Semilla):
    cantidad: int = Field(default=200, ge=2, le=2000, strict=True)
    tasa: float = Field(default=20, ge=0.01, le=100)
    forma: float = Field(default=2, ge=1, le=20)
    escala: float = Field(default=1500, ge=0.01, le=100000)

class TrayectoriaSolicitud(Semilla):
    capital: float = Field(default=50000, ge=0, le=1000000)
    politica: Literal["fija", "variable"] = "fija"

class ActuarialSolicitud(Contrato):
    capital: float = Field(default=50000, ge=0, le=1000000, strict=True)

class MonteCarloSolicitud(Semilla):
    replicas: int = Field(default=100, ge=2, le=500, strict=True)
    capitales: list[float] = Field(default=[0, 20000, 40000, 60000, 80000, 100000], min_length=1, max_length=12)

    @model_validator(mode="after")
    def validar_malla(self):
        import math
        if any(not math.isfinite(u) or not 0 <= u <= 1000000 for u in self.capitales) or self.capitales != sorted(set(self.capitales)):
            raise ValueError("Capitales únicos, ordenados y entre 0 y 1.000.000 USD")
        if len(self.capitales) * self.replicas > 3000:
            raise ValueError("Máximo 3.000 bloques didácticos (6.000 réplicas entre políticas)")
        return self

class Configuracion(Contrato):
    horizonte_anios: float
    replicas: int
    umbral_ruina: float
    nivel_confianza: float
    alfa: float
    alfa_complementaria: float
    muestra_validacion: int
    clases_chi: int
    semilla_base: int
    multiplicador: int
    modulo: int
    tasa_siniestros: float
    gamma_forma: float
    gamma_escala: float
    tasa_fija: float
    coeficiente_a: float
    exponente_b: float
    capitales: list[float]
    continuar_posruina: bool
    uniformes_por_replica: int | None = None

T = TypeVar("T")
class Respuesta(Contrato, Generic[T]):
    id: str
    estado: Literal["disponible"]
    clasificacion: Literal["didactico", "piloto", "oficial"]
    configuracion: Configuracion
    semilla: int
    horizonte: float
    replicas: int | None
    unidades: dict[str, str]
    procedencia: str
    commit: str | None
    cambios_locales: bool | None
    fecha: str | None
    advertencias: list[str]
    resultados: T

class PasoLCG(Contrato):
    anterior: int
    siguiente: int
    uniforme: float

class Secuencia(Contrato):
    pasos: list[PasoLCG]
    multiplicador: int
    modulo: int
    periodo: int
    desplazamiento: int

class Eficiencia(Contrato):
    propuestas: int
    aceptaciones: int
    eficiencia_empirica: float
    eficiencia_teorica: float | None
    eficiencia_relativa: float | None

class PasoExponencial(Contrato):
    uniforme: float
    tiempo: float

class Distribucion(Contrato):
    n: int
    muestra: list[float]
    x: list[float]
    densidad: list[float]
    media_muestral: float
    media_teorica: float
    error_estandar_media: float
    error_relativo_media: float
    varianza_muestral: float
    varianza_teorica: float
    error_relativo_varianza: float
    desviacion_estandar_muestral: float
    desviacion_estandar_teorica: float
    eficiencia: Eficiencia | None
    traza: list[PasoExponencial]
    supervivencia: list[float]
    constante_m: float | None
    propuesta: list[float]
    envolvente: list[float]

class Evento(Contrato):
    tiempo: float
    reserva: float
    evento: str
    tasa_prima: float
    reserva_anterior: float
    monto: float
    tasa_aplicada: float
    primas_acumuladas: float
    siniestros_acumulados: float
    cantidad_siniestros: int
    capital_minimo: float
    tiempo_ruina: float | None

class Serie(Contrato):
    politica: Literal["fija", "variable"]
    resultado: ResultadoReplica
    eventos: list[Evento]

class Trayectorias(Contrato):
    series: list[Serie]
    emparejamiento: str

class Actuarial(Contrato):
    prima_pura: float
    tasa_fija: float
    tasa_variable: float
    recargo_fijo: float
    reservas: list[float]
    tasas_fijas: list[float]
    tasas_variables: list[float]

class CapitalesOptimos(Contrato):
    umbral_ruina: float
    por_politica: dict[str, float | None]

class DiferenciaEmparejada(Contrato):
    capital_inicial: float
    politica_a: str
    politica_b: str
    diferencia: float
    error_estandar: float
    ic_inferior: float
    ic_superior: float
    significativa: bool

class Comparacion(Contrato):
    nivel_confianza: float
    emparejamiento: str
    presupuesto: dict
    por_politica: dict
    diferencias_emparejadas: list[DiferenciaEmparejada]

class Barrido(Contrato):
    resultados: list[ResultadoExperimento]
    capitales_optimos: CapitalesOptimos
    comparacion: Comparacion

class Experimento(Contrato):
    barrido: Barrido
    segundos: float

class ResumenExperimento(Contrato):
    id: str
    clasificacion: Literal["didactico", "piloto", "oficial"]
    replicas: int | None
    semilla: int
    procedencia: str

class Salud(Contrato):
    estado: Literal["ok"]
    version: str

class Capacidad(Contrato):
    nombre: str
    estado: Literal["disponible", "pendiente", "no_disponible"]
    detalle: str

class Sistema(Contrato):
    nombre: str
    version: str
    commit: str | None
    cambios_locales: bool | None
    capacidades: list[Capacidad]

class PuntoConvergencia(Contrato):
    politica: str
    capital: float
    puntos: list[tuple[int, float]]

class HistoriaBarridoSolicitud(Semilla):
    pass

class HistoriaFuturosSolicitud(Semilla):
    capital: float = Field(default=50000, ge=0, le=110000, strict=True)
    politicas: list[Literal["fija", "variable"]] = Field(default=["fija", "variable"], min_length=1, max_length=2)
    replicas: list[Annotated[int, Field(ge=0, le=499, strict=True)]] = Field(default=[0], min_length=1, max_length=100)

    @model_validator(mode="after")
    def validar_unicos(self):
        if len(set(self.politicas)) != len(self.politicas):
            raise ValueError("Políticas sin repetir: fija y/o variable")
        if len(set(self.replicas)) != len(self.replicas):
            raise ValueError("Réplicas sin repetir, entre 0 y 499")
        return self

class FuturoResumen(Contrato):
    ruina: bool
    tiempo_ruina: float | None
    capital_final: float
    prima_media_anual: float

class CapitalHistoria(Contrato):
    capital: float
    ruinas: int
    probabilidad_ruina: float
    ic_inferior: float
    ic_superior: float
    futuros: list[FuturoResumen]

class PoliticaHistoria(Contrato):
    politica: Literal["fija", "variable"]
    capital_optimo: float | None
    capitales: list[CapitalHistoria]

class HistoriaBarrido(Contrato):
    capitales: list[float]
    umbral_ruina: float
    nivel_confianza: float
    emparejamiento: str
    politicas: list[PoliticaHistoria]
    segundos: float

class FuturoHistoria(Contrato):
    replica: int
    politica: Literal["fija", "variable"]
    ruina: bool
    tiempo_ruina: float | None
    capital_final: float
    primas_por_anio: list[float]
    eventos: list[Evento]

class HistoriaFuturos(Contrato):
    capital: float
    capital_malla: float
    indice_malla: int
    emparejamiento: str
    futuros: list[FuturoHistoria]
