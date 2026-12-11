"""Motor de una trayectoria del proceso de reserva en tiempo continuo.

Convenciones (docs/decisiones_h0.md):
- Se simula hasta T aunque ocurra la ruina; se registra el primer instante con reserva < 0.
- Ruina estrictamente negativa: reserva == 0 no es ruina.
- Siniestro en el mismo instante que un cambio de anio: se procesa primero el siniestro
  y luego se recalcula la prima. Un siniestro en t == T se procesa; en t > T se descarta.
- El siniestro pendiente nunca se vuelve a muestrear al cruzar un cambio de anio.
"""

from collections.abc import Callable

from seguros.aleatoriedad.generador import GeneradorAleatorio
from seguros.distribuciones.distribucion import Distribucion
from seguros.dominio.modelos import ParametrosSimulacion
from seguros.dominio.politicas import PoliticaPrimas
from seguros.simulacion.resultado import PuntoTrayectoria, ResultadoReplica

FabricaDistribuciones = Callable[
    [ParametrosSimulacion, GeneradorAleatorio], tuple[Distribucion, Distribucion]
]


def distribuciones_reales(
    parametros: ParametrosSimulacion, generador: GeneradorAleatorio
) -> tuple[Distribucion, Distribucion]:
    """Tiempos entre siniestros Exponencial(lambda) y severidades Gamma(k, theta)."""
    from seguros.distribuciones.exponencial import DistribucionExponencial
    from seguros.distribuciones.gamma import DistribucionGamma

    return (
        DistribucionExponencial(parametros.tasa_siniestros, generador),
        DistribucionGamma(parametros.gamma_forma, parametros.gamma_escala, generador),
    )


class MotorSimulacion:
    def __init__(self, fabrica_distribuciones: FabricaDistribuciones = distribuciones_reales) -> None:
        self._fabrica = fabrica_distribuciones

    def simular(
        self,
        parametros: ParametrosSimulacion,
        politica: PoliticaPrimas,
        generador: GeneradorAleatorio,
        registrar_trayectoria: bool = False,
    ) -> ResultadoReplica:
        llegadas, severidades = self._fabrica(parametros, generador)
        horizonte = parametros.horizonte_anios

        t = 0.0
        reserva = parametros.capital_inicial
        anio = 1
        tasa = politica.calcular_tasa(reserva, anio)
        t_siniestro = llegadas.muestrear()

        capital_minimo = reserva
        tiempo_ruina = None
        cantidad = 0
        monto_total = 0.0
        total_primas = 0.0
        puntos = [PuntoTrayectoria(t, reserva, "inicio", tasa)] if registrar_trayectoria else None

        while True:
            limite = min(float(anio), horizonte)
            if t_siniestro <= limite:
                prima = tasa * (t_siniestro - t)
                t = t_siniestro
                severidad = severidades.muestrear()
                reserva += prima - severidad
                total_primas += prima
                monto_total += severidad
                cantidad += 1
                if reserva < capital_minimo:
                    capital_minimo = reserva
                if reserva < 0.0 and tiempo_ruina is None:
                    tiempo_ruina = t
                if puntos is not None:
                    puntos.append(PuntoTrayectoria(t, reserva, "siniestro", tasa))
                t_siniestro = t + llegadas.muestrear()
                continue

            prima = tasa * (limite - t)
            t = limite
            reserva += prima
            total_primas += prima
            if t >= horizonte:
                break
            anio += 1
            tasa = politica.calcular_tasa(reserva, anio)
            if puntos is not None:
                puntos.append(PuntoTrayectoria(t, reserva, "cambio_anio", tasa))

        if puntos is not None:
            puntos.append(PuntoTrayectoria(t, reserva, "fin", tasa))

        return ResultadoReplica(
            hubo_ruina=tiempo_ruina is not None,
            tiempo_ruina=tiempo_ruina,
            capital_final=reserva,
            capital_minimo=capital_minimo,
            cantidad_siniestros=cantidad,
            monto_total_siniestros=monto_total,
            total_primas=total_primas,
            trayectoria=tuple(puntos) if puntos is not None else (),
        )
