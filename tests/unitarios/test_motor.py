import pytest

from seguros.dominio.modelos import ParametrosSimulacion
from seguros.simulacion.motor import MotorSimulacion

INFINITO = float("inf")


class DistribucionFija:
    """Distribucion falsa: devuelve los valores dados en orden y luego `resto`."""

    def __init__(self, valores, resto=INFINITO):
        self.valores = list(valores)
        self.resto = resto

    def muestrear(self):
        return self.valores.pop(0) if self.valores else self.resto

    def media_teorica(self):
        return 0.0

    def varianza_teorica(self):
        return 0.0


class PoliticaFija:
    def __init__(self, tasa):
        self.tasa = tasa
        self.llamadas = []

    def calcular_tasa(self, reserva, anio):
        self.llamadas.append((reserva, anio))
        return self.tasa


class PoliticaPorAnio:
    """Tasa distinta segun el anio, para detectar el recalculo anual."""

    def __init__(self, tasas):
        self.tasas = tasas
        self.llamadas = []

    def calcular_tasa(self, reserva, anio):
        self.llamadas.append((reserva, anio))
        return self.tasas[anio]


def motor(entre_llegadas, severidades=()):
    def fabrica(parametros, generador):
        return DistribucionFija(entre_llegadas), DistribucionFija(severidades, resto=0.0)

    return MotorSimulacion(fabrica_distribuciones=fabrica)


def parametros(u=1000.0, horizonte=5.0):
    return ParametrosSimulacion(u, horizonte, 20.0, 2.0, 1500.0)


def test_sin_siniestros_prima_fija():
    r = motor([]).simular(parametros(1000.0), PoliticaFija(100.0), None)
    assert r.capital_final == pytest.approx(1000.0 + 100.0 * 5)
    assert r.total_primas == pytest.approx(500.0)
    assert r.hubo_ruina is False
    assert r.tiempo_ruina is None
    assert r.cantidad_siniestros == 0
    assert r.monto_total_siniestros == 0.0
    assert r.capital_minimo == 1000.0
    assert r.trayectoria == ()


def test_ruina_en_primer_instante_con_reserva_negativa():
    # t=0.5: reserva 100 + 50 = 150; siniestro 150 -> 0 (no ruina)
    # t=1.5: reserva 0 + 100 = 100; siniestro 101 -> -1 (ruina)
    r = motor([0.5, 1.0], [150.0, 101.0]).simular(parametros(100.0), PoliticaFija(100.0), None)
    assert r.hubo_ruina is True
    assert r.tiempo_ruina == pytest.approx(1.5)
    assert r.capital_minimo == pytest.approx(-1.0)
    assert r.cantidad_siniestros == 2
    assert r.monto_total_siniestros == pytest.approx(251.0)


def test_reserva_cero_no_es_ruina():
    r = motor([0.5], [150.0]).simular(parametros(100.0), PoliticaFija(100.0), None)
    assert r.hubo_ruina is False
    assert r.tiempo_ruina is None
    assert r.capital_minimo == pytest.approx(0.0)


def test_continua_hasta_T_y_conserva_primer_tiempo_de_ruina():
    r = motor([0.5, 1.0], [1000.0, 1000.0]).simular(parametros(0.0), PoliticaFija(100.0), None)
    assert r.tiempo_ruina == pytest.approx(0.5)
    assert r.capital_final == pytest.approx(0.0 + 500.0 - 2000.0)


def test_cambio_de_anio_recalcula_tasa_sin_perder_siniestro_pendiente():
    politica = PoliticaPorAnio({1: 100.0, 2: 200.0, 3: 300.0, 4: 400.0, 5: 500.0})
    # unico siniestro programado en t=2.5, atraviesa los cambios de anio 1 y 2
    r = motor([2.5], [10.0]).simular(parametros(0.0), politica, None)
    assert [anio for _, anio in politica.llamadas] == [1, 2, 3, 4, 5]
    assert politica.llamadas[1] == (pytest.approx(100.0), 2)
    assert politica.llamadas[2] == (pytest.approx(300.0), 3)
    assert politica.llamadas[3] == (pytest.approx(600.0 - 10.0), 4)
    assert r.cantidad_siniestros == 1
    assert r.total_primas == pytest.approx(1500.0)
    assert r.capital_final == pytest.approx(1490.0)


def test_empate_con_cambio_de_anio_procesa_siniestro_antes_de_recalcular():
    politica = PoliticaPorAnio({1: 100.0, 2: 100.0, 3: 100.0, 4: 100.0, 5: 100.0})
    motor([1.0], [50.0]).simular(parametros(0.0), politica, None)
    assert politica.llamadas[1] == (pytest.approx(100.0 - 50.0), 2)


def test_siniestro_en_T_se_procesa():
    r = motor([5.0], [10.0]).simular(parametros(0.0), PoliticaFija(100.0), None)
    assert r.cantidad_siniestros == 1
    assert r.capital_final == pytest.approx(490.0)


def test_siniestro_despues_de_T_se_descarta():
    r = motor([5.0 + 1e-9], [10.0]).simular(parametros(0.0), PoliticaFija(100.0), None)
    assert r.cantidad_siniestros == 0
    assert r.capital_final == pytest.approx(500.0)


def test_horizonte_no_entero_cierra_en_T():
    politica = PoliticaFija(100.0)
    r = motor([]).simular(parametros(0.0, horizonte=2.5), politica, None)
    assert [anio for _, anio in politica.llamadas] == [1, 2, 3]
    assert r.capital_final == pytest.approx(250.0)


def test_trayectoria_ordenada_cuando_se_registra():
    r = motor([0.5, 1.0], [10.0, 20.0]).simular(
        parametros(0.0), PoliticaFija(100.0), None, registrar_trayectoria=True
    )
    tiempos = [p.tiempo for p in r.trayectoria]
    assert tiempos == sorted(tiempos)
    assert r.trayectoria[0].tiempo == 0.0 and r.trayectoria[0].evento == "inicio"
    assert r.trayectoria[-1].tiempo == 5.0 and r.trayectoria[-1].evento == "fin"
    eventos = [p.evento for p in r.trayectoria]
    assert eventos.count("siniestro") == 2
    assert eventos.count("cambio_anio") == 4
    assert r.trayectoria[-1].reserva == pytest.approx(r.capital_final)


def test_sin_registro_trayectoria_vacia():
    r = motor([0.5], [10.0]).simular(parametros(0.0), PoliticaFija(100.0), None, registrar_trayectoria=False)
    assert r.trayectoria == ()
