"""Casos de revision de Ola 4, sin sustituir el motor de produccion."""
from statistics import variance

import pytest

import seguros.experimentacion.barrido as modulo
from seguros.aplicacion.casos_uso import escenarios
from seguros.infraestructura.configuracion import cargar_configuracion
from seguros.simulacion.resultado import ResultadoReplica


@pytest.mark.parametrize("ruinas", [0, 5, 100])
def test_metricas_con_replicas_controladas(monkeypatch, ruinas):
    config = cargar_configuracion("config/dev.json")
    config.update(replicas=100, capitales=[0])

    class MotorControlado:
        def __init__(self):
            self.indice = 0

        def simular(self, parametros, politica, generador, registrar_trayectoria=False):
            assert registrar_trayectoria is False
            i = self.indice
            self.indice += 1
            return ResultadoReplica(i < ruinas, 2.0 if i < ruinas else None,
                                    float(i), 0.0, 0, 0.0, 0.0)

    monkeypatch.setattr(modulo, "MotorSimulacion", MotorControlado)
    resultado = modulo.barrer_capital(escenarios(config)[:1])
    r = resultado.resultados[0]
    assert r.cantidad_ruinas == ruinas
    assert r.probabilidad_ruina == ruinas / 100
    assert r.error_estandar == pytest.approx((r.probabilidad_ruina * (1-r.probabilidad_ruina)/100)**.5)
    assert r.media_capital_final == 49.5
    assert r.varianza_capital_final == variance(range(100))
    assert r.tiempo_medio_ruina == (2.0 if ruinas else None)
    assert r.convergencia[-1] == (100, ruinas / 100)
    if ruinas == 0:
        assert r.ic_superior > 0
        assert modulo.intervalo_normal(0, 100) == (0, 0)
    if ruinas == 100:
        assert resultado.capitales_optimos["por_politica"]["fija"] is None


def test_rechaza_una_replica():
    config = cargar_configuracion("config/dev.json")
    config.update(replicas=1, capitales=[0])
    with pytest.raises(ValueError, match="al menos 2"):
        modulo.barrer_capital(escenarios(config))
