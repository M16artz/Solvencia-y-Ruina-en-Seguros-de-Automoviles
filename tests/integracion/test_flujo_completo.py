import pytest
from seguros.aplicacion.casos_uso import ejecutar
from seguros.infraestructura.configuracion import cargar_configuracion
from seguros.experimentacion.resultado import ResultadoBarrido,ResultadoExperimento

def falso(escenarios,**_):
    return ResultadoBarrido(tuple(ResultadoExperimento(e.parametros.capital_inicial,e.tipo_politica,e.replicas,10,.01,.003,.004,.016,100.,20.,1.,(90.,110.),((100,.02),(1000,.01))) for e in escenarios),{}, {})

def test_integracion_con_fake(tmp_path):
    c=cargar_configuracion("config/dev.json"); r=ejecutar(c,tmp_path,barrer=falso)
    assert len(r.resultados)==24
    for p in ("tablas/barrido.csv","tablas/barrido.json","graficas/riesgo.png","graficas/capital_0.png","graficas/convergencia_0.png"): assert (tmp_path/p).is_file()

def test_integracion_real(tmp_path):
    pytest.importorskip("seguros.experimentacion.barrido")
    c=cargar_configuracion("config/dev.json")
    a=ejecutar(c,tmp_path/"a"); b=ejecutar(c,tmp_path/"b")
    assert a==b
    assert len(a.resultados)==24
    assert all(r.replicas==1000 for r in a.resultados)
    assert (tmp_path/"a/graficas/riesgo.png").is_file()
