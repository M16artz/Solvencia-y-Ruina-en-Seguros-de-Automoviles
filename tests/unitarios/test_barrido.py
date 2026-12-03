"""Pruebas del barrido de capital (Cael).

Usan una malla reducida del config de desarrollo para que la suite sea rapida;
la prueba de integracion real sigue cubriendo la corrida completa.
"""
from __future__ import annotations

import json
from collections import Counter
from dataclasses import replace

import pytest

import seguros.experimentacion.barrido as barrido
from seguros.aplicacion.casos_uso import escenarios
from seguros.experimentacion.barrido import (
    UNIFORMES_POR_REPLICA,
    ErrorPresupuestoAgotado,
    barrer_capital,
    intervalo_normal,
    intervalo_wilson,
)
from seguros.infraestructura.configuracion import cargar_configuracion


def _config_pequena(**cambios):
    config = dict(cargar_configuracion("config/dev.json"))
    config["replicas"] = 30
    config["capitales"] = [0, 50000]
    config.update(cambios)
    return config


def _escenarios_pequenos():
    return escenarios(_config_pequena())


def test_estructura_y_determinismo():
    lista = _escenarios_pequenos()
    primera = barrer_capital(lista)
    segunda = barrer_capital(lista)

    assert primera == segunda
    assert len(primera.resultados) == 4
    assert {r.politica_primas for r in primera.resultados} == {"fija", "variable"}

    for resultado in primera.resultados:
        assert resultado.replicas == 30
        assert 0.0 <= resultado.probabilidad_ruina <= 1.0
        assert 0 <= resultado.cantidad_ruinas <= resultado.replicas
        assert (resultado.cantidad_ruinas == 0) == (
            resultado.tiempo_medio_ruina is None
        )
        assert len(resultado.capitales_finales) == 30
        assert resultado.ic_inferior <= resultado.probabilidad_ruina
        assert resultado.probabilidad_ruina <= resultado.ic_superior
        assert resultado.convergencia
        assert resultado.convergencia[-1][0] == 30
        assert resultado.convergencia[-1][1] == pytest.approx(
            resultado.probabilidad_ruina
        )


def test_emparejamiento_reutiliza_el_mismo_subflujo_por_capital(monkeypatch):
    lista = _escenarios_pequenos()
    llamadas = []
    original = barrido.crear_subflujo

    def espia(semilla_base, indice_escenario, indice_replica, presupuesto):
        llamadas.append((indice_escenario, indice_replica))
        return original(semilla_base, indice_escenario, indice_replica, presupuesto)

    monkeypatch.setattr(barrido, "crear_subflujo", espia)
    barrer_capital(lista)

    conteo = Counter(llamadas)
    # 2 capitales x 30 replicas: cada bloque se usa una vez por politica.
    assert len(conteo) == 2 * 30
    assert set(conteo.values()) == {2}


def test_control_de_agotamiento():
    with pytest.raises(ErrorPresupuestoAgotado, match="uniformes_por_replica"):
        barrer_capital(_escenarios_pequenos(), uniformes_por_replica=1)


def test_intervalos_wilson_y_normal():
    inferior, superior = intervalo_wilson(0, 100)
    assert inferior == 0.0
    assert 0.03 < superior < 0.04

    inferior, superior = intervalo_wilson(50, 100)
    assert inferior == pytest.approx(0.4038, abs=1e-3)
    assert superior == pytest.approx(0.5962, abs=1e-3)

    inferior, superior = intervalo_normal(50, 100)
    assert inferior == pytest.approx(0.4020, abs=1e-3)
    assert superior == pytest.approx(0.5980, abs=1e-3)


def test_validaciones_de_entrada():
    lista = _escenarios_pequenos()
    with pytest.raises(ValueError):
        barrer_capital([])
    with pytest.raises(ValueError):
        barrer_capital(lista + [lista[0]])
    with pytest.raises(ValueError):
        barrer_capital([replace(lista[0], semilla_base=999), lista[1]])
    with pytest.raises(ValueError):
        barrer_capital([replace(lista[0], tipo_politica="otra"), lista[1]])
    with pytest.raises(ValueError):
        barrer_capital(lista, umbral_ruina=1.5)
    with pytest.raises(ValueError):
        barrer_capital(lista, nivel_confianza=0.0)
    with pytest.raises(ValueError):
        barrer_capital(lista, uniformes_por_replica=0)


def test_presupuesto_cubre_el_consumo_real_y_es_factible():
    from seguros.aleatoriedad.semillas import PresupuestoSemillas, crear_subflujo
    from seguros.dominio.modelos import ParametrosSimulacion
    from seguros.dominio.politicas import PoliticaPrimaFija
    from seguros.simulacion.motor import MotorSimulacion

    parametros = ParametrosSimulacion(50000.0, 5.0, 20.0, 2.0, 1500.0)
    presupuesto = PresupuestoSemillas(1, 500, 5000)
    motor = MotorSimulacion()
    politica = PoliticaPrimaFija(72000.0)
    consumos = []
    for replica in range(500):
        generador = crear_subflujo(12345, 0, replica, presupuesto)
        motor.simular(parametros, politica, generador)
        consumos.append(generador.consumidos)

    assert max(consumos) < UNIFORMES_POR_REPLICA
    oficial = PresupuestoSemillas(12, 50000, UNIFORMES_POR_REPLICA)
    assert oficial.fraccion_utilizada < 0.5


def test_capitales_optimos_y_comparacion_serializables():
    resultado = barrer_capital(_escenarios_pequenos())

    json.dumps(resultado.capitales_optimos, allow_nan=False)
    json.dumps(resultado.comparacion, allow_nan=False)

    assert set(resultado.capitales_optimos["por_politica"]) == {"fija", "variable"}
    assert resultado.capitales_optimos["umbral_ruina"] == 0.05
    assert len(resultado.comparacion["diferencias_emparejadas"]) == 2
    for diferencia in resultado.comparacion["diferencias_emparejadas"]:
        assert diferencia["ic_inferior"] <= diferencia["diferencia"]
        assert diferencia["diferencia"] <= diferencia["ic_superior"]
