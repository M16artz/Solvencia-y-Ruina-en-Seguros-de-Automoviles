from dataclasses import replace

import matplotlib.pyplot as plt
import pytest
from PIL import Image

from seguros.presentacion import graficas
from seguros.simulacion.resultado import PuntoTrayectoria
from seguros.experimentacion.resultado import ResultadoExperimento


def resultado():
    return ResultadoExperimento(50000, "variable", 100, 5, .05, .02,
                                .02, .1, 60000, 100, 2, (59000, 61000), ((50, .06), (100, .05)))


@pytest.mark.parametrize("tipo", ["lcg", "exponencial", "gamma", "trayectorias", "riesgo", "capital", "convergencia"])
def test_siete_graficas_png_300dpi_y_cierre(tmp_path, tipo):
    ruta = tmp_path / f"{tipo}.png"
    r = resultado()
    if tipo in ("lcg", "exponencial", "gamma"):
        graficas.histograma([.1, .2, .5, .7], ruta, tipo, "USD" if tipo == "gamma" else "años" if tipo == "exponencial" else "U (adimensional)", ([0, 1], [1, 1]))
    elif tipo == "trayectorias":
        graficas.trayectorias([("variable", (PuntoTrayectoria(0, 1, "inicio", 2), PuntoTrayectoria(1, 3, "fin", 2)))], ruta)
    elif tipo == "riesgo":
        graficas.riesgo([r], ruta, .05)
    elif tipo == "capital":
        graficas.histograma(r.capitales_finales, ruta, "Capital final U(5 años)", "USD", politica="variable")
    else:
        graficas.convergencia(r.convergencia, ruta, "variable", 50000)
    with Image.open(ruta) as imagen:
        assert imagen.format == "PNG"
        assert imagen.info["dpi"] == pytest.approx((300, 300), abs=.1)
    assert not plt.get_fignums()


def test_colores_no_dependen_del_orden_o_la_presencia_de_otra_politica(tmp_path, monkeypatch):
    colores = []
    guardar = graficas.guardar

    def inspeccionar(fig, ruta):
        colores.append(fig.axes[0].lines[0].get_color())
        guardar(fig, ruta)

    monkeypatch.setattr(graficas, "guardar", inspeccionar)
    graficas.riesgo([resultado()], tmp_path / "riesgo.png", .05)
    graficas.convergencia([(1, .5)], tmp_path / "convergencia.png", "variable")
    assert colores == [graficas.COLORES_POLITICAS["variable"]] * 2


@pytest.mark.parametrize("accion", [
    lambda p: graficas.histograma([], p, "Vacio", "USD"),
    lambda p: graficas.histograma([float("nan")], p, "Invalido", "USD"),
    lambda p: graficas.histograma([1], p, "Incompleto", "USD", ([0, 1], [1])),
    lambda p: graficas.trayectorias([], p),
    lambda p: graficas.trayectorias([("fija", ())], p),
    lambda p: graficas.riesgo([], p, .05),
    lambda p: graficas.riesgo([replace(resultado(), ic_superior=None)], p, .05),
    lambda p: graficas.convergencia([], p),
    lambda p: graficas.convergencia([(1,)], p),
])
def test_datos_vacios_o_incompletos_se_rechazan(tmp_path, accion):
    with pytest.raises(ValueError):
        accion(tmp_path / "invalida.png")
    assert not (tmp_path / "invalida.png").exists()
    assert not plt.get_fignums()


def test_cierra_figura_si_falla_la_escritura(tmp_path, monkeypatch):
    fig = plt.figure()

    def fallo(*args, **kwargs):
        raise OSError("disco no disponible")

    monkeypatch.setattr(fig, "savefig", fallo)
    with pytest.raises(OSError):
        graficas.guardar(fig, tmp_path / "fallo.png")
    assert not plt.get_fignums()
