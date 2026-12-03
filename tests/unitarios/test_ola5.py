import csv
import json
import subprocess
import sys
from pathlib import Path

import pytest

from seguros.aplicacion.casos_uso import ejecutar, ejemplos, validar_lcg, validar_distribuciones
from seguros.infraestructura.configuracion import CLAVES, cargar_configuracion
from seguros.infraestructura.exportadores import metadatos
from seguros.presentacion.graficas import coordenadas_trayectoria
from seguros.simulacion.resultado import PuntoTrayectoria


@pytest.mark.parametrize("clave", CLAVES)
@pytest.mark.parametrize("modo", ["ausente", "nulo"])
def test_config_rechaza_campos_obligatorios(tmp_path, clave, modo):
    config = cargar_configuracion("config/dev.json")
    if modo == "ausente":
        del config[clave]
    else:
        config[clave] = None
    ruta = tmp_path / "invalida.json"
    ruta.write_text(json.dumps(config), encoding="utf-8")
    with pytest.raises(ValueError, match=clave):
        cargar_configuracion(ruta)


@pytest.mark.parametrize("valor", [None, True, 0, 1.5, 2147483647])
def test_config_presupuesto_invalido(tmp_path, valor):
    config = cargar_configuracion("config/dev.json")
    config["uniformes_por_replica"] = valor
    ruta = tmp_path / "invalida.json"
    ruta.write_text(json.dumps(config), encoding="utf-8")
    with pytest.raises(ValueError):
        cargar_configuracion(ruta)


def test_metadatos_fuera_del_repositorio(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    datos = metadatos({"semilla_base": 12345})
    assert len(datos["commit"]) == 40
    assert isinstance(datos["cambios_locales"], bool)
    assert datos["python"]
    assert datos["fecha"].endswith("+00:00")


def test_salto_vertical_en_siniestro():
    puntos = [PuntoTrayectoria(0, 100, "inicio", 20),
              PuntoTrayectoria(.5, 30, "siniestro", 20),
              PuntoTrayectoria(1, 40, "fin", 20)]
    assert coordenadas_trayectoria(puntos) == ([0, .5, .5, 1], [100, 110, 30, 40])


def test_comandos_reales_y_exportacion(tmp_path):
    config = cargar_configuracion("config/dev.json")
    config.update(replicas=10, capitales=[0, 50000], muestra_validacion=100)
    validar_lcg(config, str(tmp_path))
    validar_distribuciones(config, str(tmp_path))
    ejemplos(config, str(tmp_path))
    resultado = ejecutar(config, tmp_path)
    reporte = json.loads((tmp_path / "tablas/barrido.json").read_text(encoding="utf-8"))
    assert reporte["metadatos"]["origen"] == "motor_real"
    assert reporte["metadatos"]["segundos_simulacion"] > 0
    with (tmp_path / "tablas/barrido.csv").open(encoding="utf-8", newline="") as archivo:
        filas = list(csv.DictReader(archivo))
    assert len(filas) == len(resultado.resultados)
    assert float(filas[0]["ic_normal_superior"]) >= 0
    for nombre in ["comparacion", "convergencia", "capitales_optimos", "trayectorias",
                   "validacion_lcg", "validacion_distribuciones"]:
        assert (tmp_path / f"tablas/{nombre}.csv").stat().st_size > 0
    with (tmp_path / "tablas/validacion_distribuciones.csv").open(encoding="utf-8", newline="") as archivo:
        filas_validacion = list(csv.DictReader(archivo))
    assert "muestra" not in filas_validacion[0]
    assert "densidad" not in filas_validacion[0]
    for ruta in (tmp_path / "graficas").glob("*.png"):
        assert ruta.read_bytes().startswith(b"\x89PNG")


def test_cli_agotamiento_sin_publicar_barrido(tmp_path):
    config = cargar_configuracion("config/dev.json")
    config.update(replicas=2, capitales=[0], uniformes_por_replica=1)
    ruta = tmp_path / "agotamiento.json"
    ruta.write_text(json.dumps(config), encoding="utf-8")
    raiz = Path(__file__).resolve().parents[2]
    proceso = subprocess.run([sys.executable, str(raiz / "main.py"), "ejecutar",
                              "--config", str(ruta), "--salida", str(tmp_path / "salida")],
                             capture_output=True, text=True, timeout=30)
    assert proceso.returncode == 2
    assert "Presupuesto de uniformes agotado" in proceso.stderr
    assert "Traceback" not in proceso.stderr
    assert not (tmp_path / "salida/tablas/barrido.json").exists()
