"""Pruebas del modulo de distribuciones (Katheryn Contento).

Se usa el LCG real de Juan para las pruebas estadisticas y un generador falso
con valores fijos para las pruebas deterministas de la transformada inversa.
"""

import math

import pytest

from seguros.aleatoriedad.lcg import LCG
from seguros.distribuciones.exponencial import DistribucionExponencial
from seguros.distribuciones.gamma import DistribucionGamma
from seguros.distribuciones.validacion import validar_distribucion


class GeneradorFalso:
    """Entrega los valores indicados en orden, como el LCG de Juan."""

    def __init__(self, valores):
        self.valores = list(valores)

    def siguiente(self) -> float:
        if not self.valores:
            raise AssertionError("El generador falso se quedo sin valores")
        return self.valores.pop(0)

    def generar(self, cantidad: int) -> list[float]:
        return [self.siguiente() for _ in range(cantidad)]


# ---------------------------------------------------------------------------
# Exponencial
# ---------------------------------------------------------------------------

def test_exponencial_transformada_inversa_exacta():
    # U = exp(-1), lambda = 2  =>  t = -ln(U) / 2 = 0.5
    distribucion = DistribucionExponencial(2.0, GeneradorFalso([math.exp(-1)]))
    assert distribucion.muestrear() == pytest.approx(0.5)


def test_exponencial_momentos_teoricos():
    distribucion = DistribucionExponencial(20.0, GeneradorFalso([]))
    assert distribucion.media_teorica() == pytest.approx(0.05)
    assert distribucion.varianza_teorica() == pytest.approx(0.0025)


@pytest.mark.parametrize("tasa", [0.0, -1.0, float("nan"), float("inf"), True, "20"])
def test_exponencial_rechaza_tasa_invalida(tasa):
    with pytest.raises(ValueError):
        DistribucionExponencial(tasa, GeneradorFalso([]))


@pytest.mark.parametrize("valor", [0.0, 1.0, -0.5, 1.5, float("nan")])
def test_exponencial_rechaza_uniformes_fuera_del_intervalo(valor):
    distribucion = DistribucionExponencial(2.0, GeneradorFalso([valor]))
    with pytest.raises(ValueError):
        distribucion.muestrear()


def test_exponencial_muestras_positivas_y_media_consistente():
    distribucion = DistribucionExponencial(20.0, LCG(12345))
    muestra = [distribucion.muestrear() for _ in range(20000)]
    assert all(valor > 0.0 for valor in muestra)
    media = sum(muestra) / len(muestra)
    assert abs(media - distribucion.media_teorica()) / distribucion.media_teorica() < 0.03


def test_exponencial_densidad_teorica():
    distribucion = DistribucionExponencial(20.0, GeneradorFalso([]))
    assert distribucion.densidad_teorica(0.0) == pytest.approx(20.0)
    assert distribucion.densidad_teorica(-1.0) == 0.0
    assert distribucion.densidad_teorica(0.05) == pytest.approx(
        20.0 * math.exp(-1.0)
    )


# ---------------------------------------------------------------------------
# Gamma
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("forma", [0.5, 0.0, -1.0, float("nan"), float("inf"), True])
def test_gamma_rechaza_forma_menor_que_uno(forma):
    with pytest.raises(ValueError):
        DistribucionGamma(forma, 1500.0, GeneradorFalso([]))


@pytest.mark.parametrize("escala", [0.0, -1.0, float("nan"), float("inf"), True])
def test_gamma_rechaza_escala_invalida(escala):
    with pytest.raises(ValueError):
        DistribucionGamma(2.0, escala, GeneradorFalso([]))


def test_gamma_k_uno_se_reduce_a_exponencial_estandarizada():
    # Para k=1 la envolvente coincide con la densidad: no hay rechazos.
    distribucion = DistribucionGamma(1.0, 2.0, GeneradorFalso([math.exp(-1)]))
    assert distribucion.muestrear() == pytest.approx(2.0)
    assert distribucion.propuestas == 1
    assert distribucion.aceptaciones == 1
    assert distribucion.eficiencia_teorica == pytest.approx(1.0)


def test_gamma_muestras_estrictamente_positivas():
    distribucion = DistribucionGamma(2.0, 1500.0, LCG(987654))
    muestra = [distribucion.muestrear() for _ in range(5000)]
    assert all(valor > 0.0 for valor in muestra)
    assert distribucion.propuestas > distribucion.aceptaciones
    assert distribucion.aceptaciones == len(muestra)


def test_gamma_momentos_teoricos():
    distribucion = DistribucionGamma(2.0, 1500.0, GeneradorFalso([]))
    assert distribucion.media_teorica() == pytest.approx(3000.0)
    assert distribucion.varianza_teorica() == pytest.approx(4_500_000.0)


def test_gamma_media_y_varianza_muestrales_consisten():
    distribucion = DistribucionGamma(2.0, 1500.0, LCG(12345))
    muestra = [distribucion.muestrear() for _ in range(20000)]
    media = sum(muestra) / len(muestra)
    varianza = sum((valor - media) ** 2 for valor in muestra) / (len(muestra) - 1)
    assert abs(media - distribucion.media_teorica()) / distribucion.media_teorica() < 0.02
    assert (
        abs(varianza - distribucion.varianza_teorica())
        / distribucion.varianza_teorica()
        < 0.05
    )


def test_gamma_eficiencia_empirica_cerca_de_la_teorica():
    distribucion = DistribucionGamma(2.0, 1500.0, LCG(12345))
    cantidad = 10000
    [distribucion.muestrear() for _ in range(cantidad)]
    assert distribucion.aceptaciones == cantidad
    assert distribucion.eficiencia_empirica == pytest.approx(
        distribucion.eficiencia_teorica, abs=0.03
    )
    assert distribucion.constante_m == pytest.approx(4.0 / math.e)


def test_gamma_constante_m_optima_para_varios_k():
    for forma in (1.0, 1.5, 2.0, 5.0, 20.0):
        distribucion = DistribucionGamma(forma, 1.0, GeneradorFalso([]))
        esperada = math.exp(
            forma * math.log(forma) - (forma - 1.0) - math.lgamma(forma)
        )
        assert distribucion.constante_m == pytest.approx(esperada)
        assert distribucion.eficiencia_teorica == pytest.approx(1.0 / esperada)


def test_gamma_densidad_teorica():
    distribucion = DistribucionGamma(2.0, 1500.0, GeneradorFalso([]))
    assert distribucion.densidad_teorica(0.0) == 0.0
    assert distribucion.densidad_teorica(-1.0) == 0.0
    # Densidad Gamma(2, 1500) evaluada en su media (k*theta = 3000).
    esperada = 3000.0 * math.exp(-2.0) / (1500.0**2)
    assert distribucion.densidad_teorica(3000.0) == pytest.approx(esperada)


# ---------------------------------------------------------------------------
# Validacion y reproducibilidad
# ---------------------------------------------------------------------------

def test_validar_distribucion_entrega_estructura_para_graficas():
    reporte = validar_distribucion(
        DistribucionExponencial(20.0, LCG(12345)), cantidad=5000
    )
    assert reporte["n"] == 5000
    assert len(reporte["muestra"]) == 5000
    assert len(reporte["x"]) == len(reporte["densidad"]) == 200
    assert all(valor >= 0.0 for valor in reporte["densidad"])
    assert reporte["media_teorica"] == pytest.approx(0.05)
    assert reporte["error_relativo_media"] < 0.05
    assert reporte["error_relativo_varianza"] < 0.10
    assert reporte["eficiencia"] is None


def test_validar_gamma_reporta_eficiencia_de_aceptacion_rechazo():
    reporte = validar_distribucion(
        DistribucionGamma(2.0, 1500.0, LCG(12345)), cantidad=5000
    )
    eficiencia = reporte["eficiencia"]
    assert eficiencia is not None
    assert eficiencia["aceptaciones"] == 5000
    assert eficiencia["propuestas"] > eficiencia["aceptaciones"]
    assert eficiencia["eficiencia_empirica"] == pytest.approx(
        eficiencia["eficiencia_teorica"], abs=0.04
    )
    assert eficiencia["eficiencia_relativa"] == pytest.approx(1.0, abs=0.06)
    assert reporte["error_relativo_media"] < 0.05
    assert reporte["error_relativo_varianza"] < 0.10


@pytest.mark.parametrize("cantidad", [1, 0, -1, 1.5, True, "100"])
def test_validar_distribucion_rechaza_cantidad_invalida(cantidad):
    with pytest.raises(ValueError):
        validar_distribucion(DistribucionExponencial(20.0, LCG(1)), cantidad)


def test_reproducibilidad_con_el_mismo_lcg():
    primera = DistribucionGamma(2.0, 1500.0, LCG(12345))
    segunda = DistribucionGamma(2.0, 1500.0, LCG(12345))
    assert [primera.muestrear() for _ in range(100)] == [
        segunda.muestrear() for _ in range(100)
    ]
