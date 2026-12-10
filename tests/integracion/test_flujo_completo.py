import pytest
from seguros.aplicacion.casos_uso import ejecutar
from seguros.aplicacion.casos_uso import validar_lcg, validar_distribuciones, ejemplos, ejecutar_monte_carlo, escenarios
from seguros.infraestructura.configuracion import cargar_configuracion
from seguros.experimentacion.resultado import ResultadoBarrido,ResultadoExperimento
import json
import csv
from dataclasses import replace

def falso(escenarios,**_):
    return ResultadoBarrido(tuple(ResultadoExperimento(e.parametros.capital_inicial,e.tipo_politica,e.replicas,10,.01,.003,.004,.016,100.,20.,1.,(90.,110.),((100,.02),(1000,.01))) for e in escenarios),{}, {})

def test_integracion_con_fake(tmp_path):
    c=cargar_configuracion("config/dev.json"); r=ejecutar(c,tmp_path,barrer=falso)
    assert len(r.resultados)==24
    for p in ("tablas/barrido.csv","tablas/barrido.json","graficas/riesgo.png","graficas/capital_0.png","graficas/convergencia_0.png"): assert (tmp_path/p).is_file()

def test_integracion_real(tmp_path):
    from seguros.experimentacion.barrido import barrer_capital
    assert callable(barrer_capital)
    c=cargar_configuracion("config/dev.json")
    a=ejecutar(c,tmp_path/"a",configuracion="config/dev.json")
    b=ejecutar(c,tmp_path/"b",configuracion="config/dev.json")
    assert a==b
    assert len(a.resultados)==24
    assert all(r.replicas==1000 for r in a.resultados)
    assert (tmp_path/"a/graficas/riesgo.png").is_file()
    validar_lcg(c, tmp_path/"a", configuracion="config/dev.json")
    validar_distribuciones(c, tmp_path/"a", configuracion="config/dev.json")
    ejemplos(c, tmp_path/"a", configuracion="config/dev.json")
    reporte = json.loads((tmp_path/"a/tablas/barrido.json").read_text(encoding="utf-8"))
    assert reporte["metadatos"]["tipo_ejecucion"] == "piloto"
    assert reporte["metadatos"]["replicas"] == 1000
    assert reporte["metadatos"]["configuracion"]["ruta"].endswith("dev.json")
    assert len(list((tmp_path/"a/graficas").glob("*.png"))) == 53
    with (tmp_path/"a/tablas/capitales_finales.csv").open(encoding="utf-8", newline="") as archivo:
        assert sum(1 for _ in csv.DictReader(archivo)) == 24000


def test_monte_carlo_individual_reproducible(tmp_path):
    c = cargar_configuracion("config/dev.json")
    c["replicas"] = 10
    a = ejecutar_monte_carlo(c, tmp_path/"a", "variable", 50000)
    b = ejecutar_monte_carlo(c, tmp_path/"b", "variable", 50000)
    assert a == b
    assert a.politica_primas == "variable"
    assert a.capital_inicial == 50000
    assert a.replicas == 10
    with pytest.raises(ValueError, match="politica"):
        ejecutar_monte_carlo(c, tmp_path/"c", "desconocida")


def test_barrido_vacio_no_se_publica(tmp_path):
    c = cargar_configuracion("config/dev.json")
    with pytest.raises(ValueError, match="no produjo resultados"):
        ejecutar(c, tmp_path, barrer=lambda *args, **kwargs: ResultadoBarrido((), {}, {}))
    assert not (tmp_path/"tablas/barrido.json").exists()


def test_optimo_none_y_datos_opcionales_ausentes(tmp_path):
    c = cargar_configuracion("config/dev.json")
    r = replace(falso(escenarios(c)[:1]).resultados[0],
                capitales_finales=(), convergencia=(), tiempo_medio_ruina=None)
    ejecutar(c, tmp_path, barrer=lambda *args, **kwargs: ResultadoBarrido(
        (r,), {"por_politica": {"fija": None}}, {},
    ))
    reporte = json.loads((tmp_path/"tablas/barrido.json").read_text(encoding="utf-8"))
    assert reporte["resultado"]["capitales_optimos"]["por_politica"]["fija"] is None
    assert len(reporte["metadatos"]["limitaciones"]) == 3
    with (tmp_path/"tablas/capitales_optimos.csv").open(encoding="utf-8", newline="") as archivo:
        fila = next(csv.DictReader(archivo))
        assert fila["capital_optimo"] == ""
        assert fila["estado"] == "sin_capital_en_malla"
    assert not (tmp_path/"graficas/capital_0.png").exists()
    assert (tmp_path/"graficas/riesgo.png").exists()
