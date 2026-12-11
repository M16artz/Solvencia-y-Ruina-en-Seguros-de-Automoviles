import csv
import json
import math
import pytest

from seguros.aleatoriedad.lcg import LCG
from seguros.aplicacion import casos_uso
from seguros.dominio.calibracion import (
    ajustar_ley_potencia,
    calibrar_de_vylder,
    parametros_de_vylder,
    probabilidad_ruina_ultima_de_vylder,
    resolver_recargo_de_vylder,
)
from seguros.dominio.modelos import ParametrosSimulacion, prima_pura
from seguros.dominio.politicas import PoliticaPrimaVariable
from seguros.infraestructura.configuracion import cargar_configuracion, guardar_configuracion
from seguros.presentacion.consola import main as consola_main
from seguros.simulacion.motor import MotorSimulacion


def test_de_vylder_es_exacto_para_exponencial():
    params = parametros_de_vylder(tasa_siniestros=20.0, gamma_forma=1.0, gamma_escala=3000.0)
    assert params.tasa_equivalente == pytest.approx(20.0)
    assert params.beta_equivalente == pytest.approx(1.0 / 3000.0)
    assert params.alfa_cero == pytest.approx(1.0)

    for u in (0.0, 10000.0, 50000.0):
        for rho in (0.1, 0.2, 0.5):
            exacta = (1.0 / (1.0 + rho)) * math.exp(-(rho * u) / ((1.0 + rho) * 3000.0))
            assert probabilidad_ruina_ultima_de_vylder(u, rho, params) == pytest.approx(exacta, rel=1e-12)


@pytest.mark.parametrize("objetivo", [0.01, 0.05, 0.10])
def test_inversion_recargo_alcanza_objetivo_ruina_ultima(objetivo):
    params = parametros_de_vylder(20.0, 2.0, 1500.0)
    recargos = []
    for u in (10000.0, 30000.0, 50000.0, 100000.0):
        rho = resolver_recargo_de_vylder(u, objetivo, params)
        assert rho > 0.0
        assert probabilidad_ruina_ultima_de_vylder(u, rho, params) == pytest.approx(objetivo, rel=1e-10)
        recargos.append(rho)
    assert recargos == sorted(recargos, reverse=True)


def test_calibracion_malla_proyecto_conserva_teorico_mayor_a_1_y_diferencia_aplicado():
    capitales = [10000 * i for i in range(12)]
    res = calibrar_de_vylder(20.0, 2.0, 1500.0, capitales, 0.05)

    assert res.horizonte_calibracion == "infinito"
    assert res.capitales_excluidos == (0.0,)
    assert res.capitales_con_recargo_teorico_mayor_a_1 == (10000.0,)
    assert res.coeficiente_a > 0.0
    assert res.exponente_b < 0.0
    assert res.r2_log > 0.99
    assert len(res.puntos) == 11

    por_u = {p.capital: p for p in res.puntos}
    assert por_u[10000.0].supera_limite_teorico is True
    assert por_u[10000.0].recargo_teorico > 1.0
    assert por_u[10000.0].recargo_aplicado == pytest.approx(min(por_u[10000.0].recargo_ajustado, 1.0))

    esperados = {
        10000.0: 0.0564,
        20000.0: 0.0467,
        30000.0: 0.0449,
        50000.0: 0.0465,
        80000.0: 0.0509,
        110000.0: 0.0553,
    }
    for u, psi_esperada in esperados.items():
        assert por_u[u].probabilidad_ruina_ultima_aplicada == pytest.approx(psi_esperada, abs=1e-4)


def test_validaciones_calibracion():
    with pytest.raises(ValueError):
        parametros_de_vylder(0.0, 2.0, 1500.0)
    with pytest.raises(ValueError):
        parametros_de_vylder(20.0, 0.5, 1500.0)
    with pytest.raises(ValueError):
        calibrar_de_vylder(20.0, 2.0, 1500.0, [0.0, 10000.0], 0.05)
    with pytest.raises(ValueError):
        calibrar_de_vylder(20.0, 2.0, 1500.0, [10000.0, 20000.0], 1.0)
    with pytest.raises(ValueError):
        ajustar_ley_potencia([10000.0, 10000.0], [0.5, 0.5])


def test_guardar_configuracion_valida_antes_de_escribir(tmp_path):
    ruta = tmp_path / "cfg.json"
    c = cargar_configuracion("config/dev.json")
    guardar_configuracion(ruta, c)
    original = ruta.read_text(encoding="utf-8")

    invalida = dict(c, exponente_b=0.5)
    with pytest.raises(ValueError):
        guardar_configuracion(ruta, invalida)
    assert ruta.read_text(encoding="utf-8") == original


def test_caso_uso_cli_persistencia_y_comparacion_horizontes(tmp_path):
    cfg_path = tmp_path / "dev_copia.json"
    c = cargar_configuracion("config/dev.json")
    c["replicas"] = 20
    guardar_configuracion(cfg_path, c)

    salida = tmp_path / "out"
    consola_main([
        "calibrar-de-vylder",
        "--config", str(cfg_path),
        "--aplicar",
        "--salida", str(salida),
    ])

    actualizada = cargar_configuracion(cfg_path)
    assert {k: v for k, v in actualizada.items() if k not in ("coeficiente_a", "exponente_b")} == {
        k: v for k, v in c.items() if k not in ("coeficiente_a", "exponente_b")
    }
    assert actualizada["coeficiente_a"] == pytest.approx(32874.606025, rel=1e-6)
    assert actualizada["exponente_b"] == pytest.approx(-1.136498, rel=1e-5)

    # El motor y la politica variable consumen directamente los A y B escritos sin cambios
    p = ParametrosSimulacion(50000.0, 5.0, actualizada["tasa_siniestros"], actualizada["gamma_forma"], actualizada["gamma_escala"])
    pura = prima_pura(p)
    politica = PoliticaPrimaVariable(actualizada["coeficiente_a"], actualizada["exponente_b"], pura)
    tasa_esperada = (1.0 + min(actualizada["coeficiente_a"] * (50000.0 ** actualizada["exponente_b"]), 1.0)) * pura
    assert politica.calcular_tasa(50000.0, 1) == pytest.approx(tasa_esperada)
    sim = MotorSimulacion().simular(p, politica, LCG(12345), registrar_trayectoria=True)
    assert sim.trayectoria[0].tasa_prima == pytest.approx(tasa_esperada)

    # Reporte JSON/CSV de calibracion
    reporte_json = json.loads((salida / "tablas/calibracion_de_vylder.json").read_text(encoding="utf-8"))
    assert reporte_json["resultado"]["horizonte_calibracion"] == "infinito"
    assert len(reporte_json["metadatos"]["rutas_configuracion_actualizadas"]) == 1
    with (salida / "tablas/calibracion_de_vylder.csv").open(encoding="utf-8", newline="") as f:
        filas = list(csv.DictReader(f))
    assert len(filas) == 11

    # Ejecutar barrido corto con la config calibrada y comparar horizontes
    casos_uso.ejecutar(actualizada, salida, configuracion=cfg_path)
    consola_main([
        "calibrar-de-vylder",
        "--config", str(cfg_path),
        "--comparar-barrido", str(salida / "tablas/barrido.json"),
        "--salida", str(salida),
    ])
    with (salida / "tablas/comparacion_de_vylder_vs_5_anios.csv").open(encoding="utf-8", newline="") as f:
        comp = list(csv.DictReader(f))
    assert len(comp) == 11
    assert comp[0]["horizonte_empirico_anios"] == "5"
    assert comp[0]["probabilidad_ruina_empirica_variable"] != ""
