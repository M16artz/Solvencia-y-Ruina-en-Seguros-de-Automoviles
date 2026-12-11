import pytest

from seguros.dominio.modelos import (
    ParametrosSimulacion,
    carga_seguridad_positiva,
    hay_ruina,
    prima_pura,
)
from seguros.dominio.politicas import PoliticaPrimaFija, PoliticaPrimaVariable


PARAMETROS = ParametrosSimulacion(50000.0, 5.0, 20.0, 2.0, 1500.0)
PURA = 60000.0
COEFICIENTE_A = 0.2 * 50000.0**1.25
EXPONENTE_B = -1.25


def test_politica_fija_constante():
    politica = PoliticaPrimaFija(72000.0)
    for reserva in (-1.0, 0.0, 50000.0):
        for anio in (0, 1, 5):
            assert politica.calcular_tasa(reserva, anio) == 72000.0


def test_carga_seguridad():
    assert prima_pura(PARAMETROS) == PURA
    assert carga_seguridad_positiva(PARAMETROS, PURA) is False
    assert PoliticaPrimaFija(PURA).carga_seguridad_positiva(PARAMETROS) is False
    assert PoliticaPrimaFija(PURA - 1.0).carga_seguridad_positiva(PARAMETROS) is False
    assert PoliticaPrimaFija(PURA + 1.0).carga_seguridad_positiva(PARAMETROS) is True


def test_variable_coincide_con_calculo_manual():
    politica = PoliticaPrimaVariable(COEFICIENTE_A, EXPONENTE_B, PURA)
    recargo = min(COEFICIENTE_A * 50000.0**EXPONENTE_B, 1.0)
    assert politica.calcular_tasa(50000.0, 3) == pytest.approx((1.0 + recargo) * PURA)
    assert politica.calcular_tasa(50000.0, 3) == pytest.approx(72000.0)


def test_variable_satura_con_reserva_no_positiva():
    politica = PoliticaPrimaVariable(COEFICIENTE_A, EXPONENTE_B, PURA)
    for reserva in (0.0, -0.01, -1000.0):
        assert politica.calcular_tasa(reserva, 2) == 2.0 * PURA


def test_variable_satura_recargo_en_cota_superior():
    politica = PoliticaPrimaVariable(COEFICIENTE_A, EXPONENTE_B, PURA)
    assert politica.calcular_tasa(1.0, 0) == 2.0 * PURA


def test_ruina_es_estrictamente_negativa():
    assert hay_ruina(0.0) is False
    assert hay_ruina(-0.01) is True


def test_validaciones_de_dominio():
    with pytest.raises(ValueError):
        ParametrosSimulacion(-1.0, 5.0, 20.0, 2.0, 1500.0)
    with pytest.raises(ValueError):
        ParametrosSimulacion(0.0, 0.0, 20.0, 2.0, 1500.0)
    with pytest.raises(ValueError):
        ParametrosSimulacion(0.0, 5.0, 20.0, 0.5, 1500.0)
    with pytest.raises(ValueError):
        PoliticaPrimaFija(0.0)
    with pytest.raises(ValueError):
        PoliticaPrimaVariable(COEFICIENTE_A, EXPONENTE_B, 0.0)
