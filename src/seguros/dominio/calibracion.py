"""Calibración actuarial de parámetros (A, B) mediante la aproximación de De Vylder.

Sirve como puente entre el modelo clásico de riesgo colectivo Cramér–Lundberg
(llegadas Poisson(λ), severidades Gamma(k, θ)) y la política dinámica de primas
variables P_j = [1 + min(A · U(j-1)^B, 1)] · λ · m_1.

Nota de horizontes:
- De Vylder aproxima la probabilidad de ruina última (horizonte infinito).
- La ley potencial A · u^B es un ajuste aproximado sobre los recargos teóricos ρ_i;
  no garantiza alcanzar exactamente el objetivo en cada capital individual.
- No debe confundirse con la probabilidad de ruina empírica a horizonte finito (5 años).
"""

from collections.abc import Sequence
from dataclasses import dataclass
import math


LIMITE_RECARGO_APLICADO = 1.0


@dataclass(frozen=True)
class ParametrosDeVylder:
    tasa_siniestros: float
    gamma_forma: float
    gamma_escala: float
    prima_pura: float
    media_severidad: float
    segundo_momento: float
    tercer_momento: float
    tasa_equivalente: float
    beta_equivalente: float
    alfa_cero: float


@dataclass(frozen=True)
class PuntoCalibracion:
    capital: float
    recargo_teorico: float
    recargo_ajustado: float
    recargo_aplicado: float
    supera_limite_teorico: bool
    supera_limite_aplicado: bool
    probabilidad_ruina_ultima_objetivo: float
    probabilidad_ruina_ultima_ajustada: float
    probabilidad_ruina_ultima_aplicada: float
    error_relativo_recargo: float


@dataclass(frozen=True)
class ResultadoCalibracion:
    objetivo_ruina_ultima: float
    horizonte_calibracion: str
    parametros_de_vylder: ParametrosDeVylder
    coeficiente_a: float
    exponente_b: float
    capital_saturacion: float
    r2_log: float
    rmse_recargo: float
    capitales_excluidos: tuple[float, ...]
    capitales_con_recargo_teorico_mayor_a_1: tuple[float, ...]
    puntos: tuple[PuntoCalibracion, ...]


def _es_numero_finito(valor: float) -> bool:
    return not isinstance(valor, bool) and isinstance(valor, (int, float)) and math.isfinite(valor)


def parametros_de_vylder(
    tasa_siniestros: float,
    gamma_forma: float,
    gamma_escala: float,
) -> ParametrosDeVylder:
    """Calcula los parámetros del proceso exponencial equivalente de De Vylder."""
    if not all(_es_numero_finito(v) for v in (tasa_siniestros, gamma_forma, gamma_escala)):
        raise ValueError("Parametros actuariales no finitos para calibracion De Vylder")
    if tasa_siniestros <= 0 or gamma_forma < 1 or gamma_escala <= 0:
        raise ValueError("Parametros actuariales invalidos para calibracion De Vylder")

    lam = float(tasa_siniestros)
    k = float(gamma_forma)
    theta = float(gamma_escala)

    m1 = k * theta
    m2 = k * (k + 1.0) * theta * theta
    m3 = k * (k + 1.0) * (k + 2.0) * theta * theta * theta
    prima_pura = lam * m1

    beta_eq = 3.0 * m2 / m3
    tasa_eq = (9.0 * lam * (m2 ** 3)) / (2.0 * (m3 ** 2))
    alfa_cero = (3.0 * (m2 ** 2)) / (2.0 * m1 * m3)

    return ParametrosDeVylder(
        tasa_siniestros=lam,
        gamma_forma=k,
        gamma_escala=theta,
        prima_pura=prima_pura,
        media_severidad=m1,
        segundo_momento=m2,
        tercer_momento=m3,
        tasa_equivalente=tasa_eq,
        beta_equivalente=beta_eq,
        alfa_cero=alfa_cero,
    )


def probabilidad_ruina_ultima_de_vylder(
    capital: float,
    recargo: float,
    parametros: ParametrosDeVylder,
) -> float:
    """Evalúa ψ_DV(∞; u, ρ) = (α_0 / (ρ + α_0)) * exp(-β̃ * u * ρ / (ρ + α_0))."""
    if not _es_numero_finito(capital) or capital < 0:
        raise ValueError("El capital debe ser un numero finito no negativo")
    if not _es_numero_finito(recargo) or recargo <= 0:
        raise ValueError("El recargo de seguridad debe ser un numero finito positivo")

    x = recargo / (recargo + parametros.alfa_cero)
    return (1.0 - x) * math.exp(-parametros.beta_equivalente * float(capital) * x)


def resolver_recargo_de_vylder(
    capital: float,
    objetivo_ruina_ultima: float,
    parametros: ParametrosDeVylder,
    *,
    tolerancia: float = 1e-12,
    max_iteraciones: int = 200,
) -> float:
    """Resuelve ρ > 0 tal que ψ_DV(∞; u, ρ) = objetivo_ruina_ultima.

    Usa el cambio de variable x = ρ / (ρ + α_0) ∈ (0, 1), donde
    g(x) = (1 - x) * exp(-β̃ * u * x) - ψ* es estrictamente decreciente.
    """
    if not _es_numero_finito(capital) or capital < 0:
        raise ValueError("El capital debe ser un numero finito no negativo")
    if not _es_numero_finito(objetivo_ruina_ultima) or not (0.0 < objetivo_ruina_ultima < 1.0):
        raise ValueError("El objetivo de ruina ultima debe estar en (0, 1)")
    if not _es_numero_finito(tolerancia) or tolerancia <= 0:
        raise ValueError("La tolerancia debe ser positiva")

    u = float(capital)
    objetivo = float(objetivo_ruina_ultima)
    if u == 0.0:
        x = 1.0 - objetivo
        return parametros.alfa_cero * x / (1.0 - x)

    bu = parametros.beta_equivalente * u
    bajo = 0.0
    alto = 1.0

    for _ in range(max_iteraciones):
        medio = 0.5 * (bajo + alto)
        valor = (1.0 - medio) * math.exp(-bu * medio) - objetivo
        if abs(valor) <= tolerancia or (alto - bajo) <= 1e-15:
            return parametros.alfa_cero * medio / (1.0 - medio)
        if valor > 0.0:
            bajo = medio
        else:
            alto = medio

    medio = 0.5 * (bajo + alto)
    return parametros.alfa_cero * medio / (1.0 - medio)


def ajustar_ley_potencia(
    capitales: Sequence[float],
    recargos: Sequence[float],
) -> tuple[float, float, float, float]:
    """Ajusta ρ(u) ≈ A * u^B por mínimos cuadrados ordinarios en escala log-log.

    Devuelve (A, B, r2_log, rmse_recargo).
    """
    if len(capitales) != len(recargos) or len(capitales) < 2:
        raise ValueError("Se requieren al menos dos puntos positivos para ajustar A y B")

    xs = []
    ys = []
    us = []
    rs = []
    for u, r in zip(capitales, recargos):
        if not _es_numero_finito(u) or u <= 0:
            raise ValueError("Todos los capitales del ajuste deben ser finitos y positivos")
        if not _es_numero_finito(r) or r <= 0:
            raise ValueError("Todos los recargos del ajuste deben ser finitos y positivos")
        us.append(float(u))
        rs.append(float(r))
        xs.append(math.log(float(u)))
        ys.append(math.log(float(r)))

    if len(set(us)) < 2:
        raise ValueError("Se requieren al menos dos capitales positivos distintos")

    n = len(xs)
    media_x = sum(xs) / n
    media_y = sum(ys) / n

    sxx = sum((x - media_x) ** 2 for x in xs)
    sxy = sum((x - media_x) * (y - media_y) for x, y in zip(xs, ys))
    if sxx <= 0.0:
        raise ValueError("Varianza nula en los capitales del ajuste")

    exponente_b = sxy / sxx
    ln_a = media_y - exponente_b * media_x
    coeficiente_a = math.exp(ln_a)

    ss_res = sum((y - (ln_a + exponente_b * x)) ** 2 for x, y in zip(xs, ys))
    ss_tot = sum((y - media_y) ** 2 for y in ys)
    r2_log = 1.0 if ss_tot == 0.0 else 1.0 - (ss_res / ss_tot)

    rmse_recargo = math.sqrt(
        sum((r - coeficiente_a * (u ** exponente_b)) ** 2 for u, r in zip(us, rs)) / n
    )
    return coeficiente_a, exponente_b, r2_log, rmse_recargo


def calibrar_de_vylder(
    tasa_siniestros: float,
    gamma_forma: float,
    gamma_escala: float,
    capitales: Sequence[float],
    objetivo_ruina_ultima: float,
) -> ResultadoCalibracion:
    """Calibra (A, B) a partir de (λ, k, θ), la malla de capitales y ψ*_∞.

    Conserva todos los capitales positivos (sin descartar recargos teóricos > 1)
    y reporta separadamente el recargo teórico y el recargo efectivamente aplicado
    tras aplicar el límite superior de 1 (100 %).
    """
    params = parametros_de_vylder(tasa_siniestros, gamma_forma, gamma_escala)
    if not _es_numero_finito(objetivo_ruina_ultima) or not (0.0 < objetivo_ruina_ultima < 1.0):
        raise ValueError("El objetivo de ruina ultima debe estar en (0, 1)")

    excluidos: list[float] = []
    positivos: list[float] = []
    for valor in capitales:
        if not _es_numero_finito(valor) or valor < 0:
            raise ValueError("La malla de calibracion contiene un capital invalido")
        u = float(valor)
        if u == 0.0:
            excluidos.append(u)
        else:
            positivos.append(u)

    positivos = sorted(set(positivos))
    if len(positivos) < 2:
        raise ValueError("Se requieren al menos dos capitales positivos distintos para calibrar A y B")

    recargos_teoricos = [
        resolver_recargo_de_vylder(u, objetivo_ruina_ultima, params) for u in positivos
    ]
    coeficiente_a, exponente_b, r2_log, rmse_recargo = ajustar_ley_potencia(
        positivos, recargos_teoricos
    )
    if not (math.isfinite(coeficiente_a) and coeficiente_a > 0 and math.isfinite(exponente_b) and exponente_b < 0):
        raise ValueError("El ajuste de ley de potencia produjo parametros A/B fuera de contrato")

    capital_saturacion = coeficiente_a ** (-1.0 / exponente_b)

    puntos: list[PuntoCalibracion] = []
    sobre_limite: list[float] = []
    for u, rho_teorico in zip(positivos, recargos_teoricos):
        rho_ajustado = coeficiente_a * (u ** exponente_b)
        rho_aplicado = min(rho_ajustado, LIMITE_RECARGO_APLICADO)
        supera_teorico = rho_teorico > LIMITE_RECARGO_APLICADO
        supera_aplicado = rho_ajustado > LIMITE_RECARGO_APLICADO
        if supera_teorico:
            sobre_limite.append(u)
        puntos.append(
            PuntoCalibracion(
                capital=u,
                recargo_teorico=rho_teorico,
                recargo_ajustado=rho_ajustado,
                recargo_aplicado=rho_aplicado,
                supera_limite_teorico=supera_teorico,
                supera_limite_aplicado=supera_aplicado,
                probabilidad_ruina_ultima_objetivo=float(objetivo_ruina_ultima),
                probabilidad_ruina_ultima_ajustada=probabilidad_ruina_ultima_de_vylder(
                    u, rho_ajustado, params
                ),
                probabilidad_ruina_ultima_aplicada=probabilidad_ruina_ultima_de_vylder(
                    u, rho_aplicado, params
                ),
                error_relativo_recargo=(rho_ajustado - rho_teorico) / rho_teorico,
            )
        )

    return ResultadoCalibracion(
        objetivo_ruina_ultima=float(objetivo_ruina_ultima),
        horizonte_calibracion="infinito",
        parametros_de_vylder=params,
        coeficiente_a=coeficiente_a,
        exponente_b=exponente_b,
        capital_saturacion=capital_saturacion,
        r2_log=r2_log,
        rmse_recargo=rmse_recargo,
        capitales_excluidos=tuple(excluidos),
        capitales_con_recargo_teorico_mayor_a_1=tuple(sobre_limite),
        puntos=tuple(puntos),
    )
