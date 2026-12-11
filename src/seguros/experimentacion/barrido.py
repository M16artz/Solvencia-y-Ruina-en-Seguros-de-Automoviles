"""Barrido de capital inicial para las politicas de primas.

Contrato (docs/decisiones_h0.md): ``barrer_capital(escenarios)`` devuelve un
``ResultadoBarrido`` con un ``ResultadoExperimento`` por escenario. Las
decisiones cuantitativas (presupuesto de uniformes, emparejamiento, intervalos)
quedan registradas en ``docs/decisiones_barrido.md``.

Decisiones de implementacion, alineadas con ``docs/decisiones_h0.md``:

* **Subflujos disjuntos.** Cada ``(capital, replica)`` consume su propio bloque de
  ``uniformes_por_replica`` uniformes del LCG, creado con ``PresupuestoSemillas`` y
  ``crear_subflujo`` de Juan. La semilla base nunca se reinicia por replica: el
  bloque se obtiene con salto modular.
* **Numeros aleatorios comunes entre politicas.** A igual capital inicial, las
  politicas ``fija`` y ``variable`` comparten el mismo subflujo replica a replica.
  El emparejamiento es deliberado y se declara en ``comparacion["emparejamiento"]``;
  nunca ocurre de forma implicita. Permite comparar politicas por diferencia
  emparejada.
* **Control de agotamiento.** Si un bloque no alcanza para llegar a ``T``, se lanza
  ``ErrorPresupuestoAgotado`` indicando escenario y replica; nunca se reutilizan
  uniformes de otro subflujo.
* **Intervalos.** ``ic_inferior``/``ic_superior`` del DTO son Wilson. El intervalo
  normal se incluye en ``comparacion`` como referencia del informe.
* **Ruina.** La decide el motor (estrictamente ``reserva < 0``); aqui solo se agrega.
"""
from __future__ import annotations

import math
import statistics
from collections.abc import Sequence
from statistics import NormalDist

from seguros.aleatoriedad.semillas import PresupuestoSemillas, crear_subflujo
from seguros.dominio.modelos import prima_pura
from seguros.dominio.politicas import PoliticaPrimaFija, PoliticaPrimaVariable
from seguros.experimentacion.escenario import Escenario
from seguros.experimentacion.resultado import ResultadoBarrido, ResultadoExperimento
from seguros.simulacion.motor import MotorSimulacion

# Presupuesto de uniformes por replica.
#
# Estudio empirico (docs/decisiones_barrido.md): con los parametros oficiales
# (20 siniestros/anio, T = 5, Gamma(2, 1500)) y 20000 replicas por politica se
# observo media 395.02, desviacion 42.94 y maximo 588 uniformes por replica.
# 1000 cubre 1.70x el maximo observado (z = 14.09) y mantiene factible el
# periodo del LCG para la corrida oficial:
# 12 capitales x 50000 replicas x 1000 = 6.0e8 < 2.147e9 (27.94%).
# TODO(equipo): confirmar este valor con Juan (responsable del LCG), como pide
# docs/decisiones_h0.md; es un parametro, no una constante oculta.
UNIFORMES_POR_REPLICA = 1000
NIVEL_CONFIANZA_POR_DEFECTO = 0.95
UMBRAL_RUINA_POR_DEFECTO = 0.05
_PUNTOS_CONVERGENCIA = 20
_POLITICAS_VALIDAS = ("fija", "variable")


class ErrorPresupuestoAgotado(RuntimeError):
    """El bloque de uniformes de una replica se agoto antes de llegar a T."""


def _cuantil_normal(nivel_confianza: float) -> float:
    if isinstance(nivel_confianza, bool) or not isinstance(
        nivel_confianza, (int, float)
    ):
        raise ValueError("nivel_confianza debe ser un numero real en (0, 1)")
    valor = float(nivel_confianza)
    if not math.isfinite(valor) or not 0.0 < valor < 1.0:
        raise ValueError("nivel_confianza debe estar en (0, 1)")
    return NormalDist().inv_cdf(0.5 + valor / 2.0)


def intervalo_wilson(
    exitos: int, ensayos: int, nivel_confianza: float = NIVEL_CONFIANZA_POR_DEFECTO
) -> tuple[float, float]:
    """Intervalo de Wilson para una proporcion binomial."""
    if ensayos <= 0:
        raise ValueError("ensayos debe ser mayor que cero")
    if not 0 <= exitos <= ensayos:
        raise ValueError("exitos debe estar en [0, ensayos]")
    z = _cuantil_normal(nivel_confianza)
    p = exitos / ensayos
    denominador = 1.0 + z * z / ensayos
    centro = (p + z * z / (2.0 * ensayos)) / denominador
    mitad = (
        z
        * math.sqrt(p * (1.0 - p) / ensayos + z * z / (4.0 * ensayos * ensayos))
        / denominador
    )
    return (max(0.0, centro - mitad), min(1.0, centro + mitad))


def intervalo_normal(
    exitos: int, ensayos: int, nivel_confianza: float = NIVEL_CONFIANZA_POR_DEFECTO
) -> tuple[float, float]:
    """Intervalo normal (Wald) para una proporcion binomial, truncado a [0, 1]."""
    if ensayos <= 0:
        raise ValueError("ensayos debe ser mayor que cero")
    if not 0 <= exitos <= ensayos:
        raise ValueError("exitos debe estar en [0, ensayos]")
    z = _cuantil_normal(nivel_confianza)
    p = exitos / ensayos
    mitad = z * math.sqrt(p * (1.0 - p) / ensayos)
    return (max(0.0, p - mitad), min(1.0, p + mitad))


def _validar_escenarios(escenarios: Sequence[Escenario]) -> tuple[Escenario, ...]:
    lista = tuple(escenarios)
    if not lista:
        raise ValueError("Se requiere al menos un escenario")
    semillas = {escenario.semilla_base for escenario in lista}
    if len(semillas) != 1:
        raise ValueError("Todos los escenarios deben compartir la misma semilla base")
    replicas = {escenario.replicas for escenario in lista}
    if len(replicas) != 1:
        raise ValueError("Todos los escenarios deben compartir el mismo numero de replicas")
    if min(replicas) < 2:
        raise ValueError("Se requieren al menos 2 replicas por escenario")
    claves = [
        (escenario.tipo_politica, float(escenario.parametros.capital_inicial))
        for escenario in lista
    ]
    if len(set(claves)) != len(claves):
        raise ValueError("Hay escenarios duplicados (politica, capital inicial)")
    for escenario in lista:
        if escenario.tipo_politica not in _POLITICAS_VALIDAS:
            raise ValueError(
                f"Politica desconocida en {escenario.identificador}: "
                f"{escenario.tipo_politica!r}"
            )
    return lista


def _exigir_claves(
    parametros_politica: dict[str, float], claves: tuple[str, ...], escenario: Escenario
) -> None:
    faltantes = [clave for clave in claves if clave not in parametros_politica]
    if faltantes:
        raise ValueError(
            f"Faltan parametros de politica {faltantes} en {escenario.identificador}"
        )


def _construir_politica(escenario: Escenario) -> PoliticaPrimaFija | PoliticaPrimaVariable:
    parametros = escenario.parametros_politica
    if escenario.tipo_politica == "fija":
        _exigir_claves(parametros, ("tasa_fija",), escenario)
        return PoliticaPrimaFija(float(parametros["tasa_fija"]))
    _exigir_claves(parametros, ("coeficiente_a", "exponente_b"), escenario)
    pura = float(parametros.get("prima_pura", prima_pura(escenario.parametros)))
    return PoliticaPrimaVariable(
        float(parametros["coeficiente_a"]),
        float(parametros["exponente_b"]),
        pura,
    )


def _clave_capital(capital: float) -> str:
    return f"{capital:g}"


def _simular_escenario(
    escenario: Escenario,
    motor: MotorSimulacion,
    indice_flujo: int,
    presupuesto: PresupuestoSemillas,
    nivel_confianza: float,
) -> tuple[ResultadoExperimento, tuple[int, ...]]:
    politica = _construir_politica(escenario)
    capitales_finales: list[float] = []
    indicadores: list[int] = []
    tiempos_ruina: list[float] = []
    ruinas = 0
    paso = max(1, escenario.replicas // _PUNTOS_CONVERGENCIA)
    convergencia: list[tuple[int, float]] = []

    for replica in range(escenario.replicas):
        subflujo = crear_subflujo(
            escenario.semilla_base, indice_flujo, replica, presupuesto
        )
        try:
            resultado = motor.simular(
                escenario.parametros,
                politica,
                subflujo,
                registrar_trayectoria=False,
            )
        except ValueError as exc:
            if subflujo.agotado:
                raise ErrorPresupuestoAgotado(
                    "Subflujo agotado en "
                    f"{escenario.identificador}, replica {replica}: aumentar "
                    f"uniformes_por_replica (actual {presupuesto.uniformes_por_replica})"
                ) from exc
            raise

        capitales_finales.append(resultado.capital_final)
        indicador = 1 if resultado.hubo_ruina else 0
        indicadores.append(indicador)
        ruinas += indicador
        if resultado.tiempo_ruina is not None:
            tiempos_ruina.append(resultado.tiempo_ruina)

        completadas = replica + 1
        if completadas % paso == 0 or completadas == escenario.replicas:
            convergencia.append((completadas, ruinas / completadas))

    n = escenario.replicas
    probabilidad = ruinas / n
    error_estandar = math.sqrt(probabilidad * (1.0 - probabilidad) / n)
    ic_inferior, ic_superior = intervalo_wilson(ruinas, n, nivel_confianza)
    media = statistics.fmean(capitales_finales)
    varianza = statistics.variance(capitales_finales) if n > 1 else 0.0
    tiempo_medio = statistics.fmean(tiempos_ruina) if tiempos_ruina else None

    resultado_experimento = ResultadoExperimento(
        capital_inicial=float(escenario.parametros.capital_inicial),
        politica_primas=escenario.tipo_politica,
        replicas=n,
        cantidad_ruinas=ruinas,
        probabilidad_ruina=probabilidad,
        error_estandar=error_estandar,
        ic_inferior=ic_inferior,
        ic_superior=ic_superior,
        media_capital_final=media,
        varianza_capital_final=varianza,
        tiempo_medio_ruina=tiempo_medio,
        capitales_finales=tuple(capitales_finales),
        convergencia=tuple(convergencia),
    )
    return resultado_experimento, tuple(indicadores)


def _capital_optimo(
    resultados: Sequence[ResultadoExperimento], umbral_ruina: float
) -> float | None:
    for resultado in sorted(resultados, key=lambda item: item.capital_inicial):
        if resultado.probabilidad_ruina <= umbral_ruina:
            return resultado.capital_inicial
    return None


def _diferencias_emparejadas(
    indicadores: dict[tuple[str, float], tuple[int, ...]],
    capitales: Sequence[float],
    politicas: Sequence[str],
    nivel_confianza: float,
) -> list[dict[str, object]]:
    z = _cuantil_normal(nivel_confianza)
    diferencias: list[dict[str, object]] = []
    for capital in capitales:
        for i, politica_a in enumerate(politicas):
            for politica_b in politicas[i + 1 :]:
                muestra_a = indicadores[(politica_a, capital)]
                muestra_b = indicadores[(politica_b, capital)]
                pares = [a - b for a, b in zip(muestra_a, muestra_b, strict=True)]
                n = len(pares)
                media = statistics.fmean(pares)
                varianza = statistics.variance(pares) if n > 1 else 0.0
                error = math.sqrt(varianza / n)
                inferior = media - z * error
                superior = media + z * error
                diferencias.append(
                    {
                        "capital_inicial": capital,
                        "politica_a": politica_a,
                        "politica_b": politica_b,
                        "diferencia": media,
                        "error_estandar": error,
                        "ic_inferior": inferior,
                        "ic_superior": superior,
                        "significativa": inferior > 0.0 or superior < 0.0,
                    }
                )
    return diferencias


def barrer_capital(
    escenarios: Sequence[Escenario],
    *,
    nivel_confianza: float = NIVEL_CONFIANZA_POR_DEFECTO,
    umbral_ruina: float = UMBRAL_RUINA_POR_DEFECTO,
    uniformes_por_replica: int = UNIFORMES_POR_REPLICA,
) -> ResultadoBarrido:
    """Simula la malla de capitales para cada politica y agrega los resultados.

    ``escenarios`` debe traer la malla completa (una entrada por politica y
    capital). Las politicas se emparejan por capital inicial con los mismos
    numeros aleatorios, tal como se documenta en ``comparacion``.
    """
    lista = _validar_escenarios(escenarios)
    if isinstance(uniformes_por_replica, bool) or not isinstance(
        uniformes_por_replica, int
    ):
        raise ValueError("uniformes_por_replica debe ser un entero")
    if not 0.0 <= umbral_ruina <= 1.0:
        raise ValueError("umbral_ruina debe estar en [0, 1]")
    # Valida nivel_confianza y el presupuesto antes de simular.
    _cuantil_normal(nivel_confianza)

    capitales = sorted({float(escenario.parametros.capital_inicial) for escenario in lista})
    indice_por_capital = {capital: indice for indice, capital in enumerate(capitales)}
    presupuesto = PresupuestoSemillas(
        cantidad_escenarios=len(capitales),
        replicas_por_escenario=max(escenario.replicas for escenario in lista),
        uniformes_por_replica=uniformes_por_replica,
    )

    motor = MotorSimulacion()
    resultados: list[ResultadoExperimento] = []
    indicadores: dict[tuple[str, float], tuple[int, ...]] = {}
    ordenados = sorted(
        lista,
        key=lambda escenario: (
            escenario.tipo_politica,
            float(escenario.parametros.capital_inicial),
        ),
    )
    for escenario in ordenados:
        capital = float(escenario.parametros.capital_inicial)
        resultado, muestra = _simular_escenario(
            escenario,
            motor,
            indice_por_capital[capital],
            presupuesto,
            nivel_confianza,
        )
        resultados.append(resultado)
        indicadores[(escenario.tipo_politica, capital)] = muestra

    politicas = sorted({escenario.tipo_politica for escenario in lista})
    por_politica: dict[str, dict[str, object]] = {}
    for politica in politicas:
        propios = [r for r in resultados if r.politica_primas == politica]
        por_politica[politica] = {
            "capital_optimo": _capital_optimo(propios, umbral_ruina),
            "ic_wilson_por_capital": {
                _clave_capital(r.capital_inicial): list(
                    intervalo_wilson(
                        r.cantidad_ruinas, r.replicas, nivel_confianza
                    )
                )
                for r in propios
            },
            "ic_normal_por_capital": {
                _clave_capital(r.capital_inicial): list(
                    intervalo_normal(
                        r.cantidad_ruinas, r.replicas, nivel_confianza
                    )
                )
                for r in propios
            },
        }

    capitales_optimos = {
        "umbral_ruina": umbral_ruina,
        "por_politica": {
            politica: por_politica[politica]["capital_optimo"]
            for politica in politicas
        },
    }
    comparacion = {
        "nivel_confianza": float(nivel_confianza),
        "emparejamiento": (
            "numeros aleatorios comunes por capital inicial entre politicas; "
            "subflujos disjuntos por replica"
        ),
        "presupuesto": presupuesto.resumen(),
        "por_politica": por_politica,
        "diferencias_emparejadas": _diferencias_emparejadas(
            indicadores, capitales, politicas, nivel_confianza
        ),
    }
    return ResultadoBarrido(
        resultados=tuple(resultados),
        capitales_optimos=capitales_optimos,
        comparacion=comparacion,
    )


__all__ = [
    "ErrorPresupuestoAgotado",
    "NIVEL_CONFIANZA_POR_DEFECTO",
    "UMBRAL_RUINA_POR_DEFECTO",
    "UNIFORMES_POR_REPLICA",
    "barrer_capital",
    "intervalo_normal",
    "intervalo_wilson",
]
