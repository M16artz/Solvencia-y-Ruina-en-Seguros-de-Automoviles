import json
import pytest
from seguros.infraestructura.configuracion import cargar_configuracion
from seguros.infraestructura.exportadores import guardar_json,guardar_csv
from seguros.infraestructura.exportadores import metadatos, normalizar
from dataclasses import dataclass
import csv
import numpy as np

def test_config(tmp_path):
    c=cargar_configuracion("config/dev.json"); assert c["replicas"]==1000
    for clave in ("gamma_forma","semilla_base"):
        malo=dict(c); malo[clave]=None; p=tmp_path/"mal.json"; p.write_text(json.dumps(malo))
        with pytest.raises(ValueError): cargar_configuracion(p)

def test_exportacion(tmp_path):
    guardar_json(tmp_path/"a.json",{"x":1}); guardar_csv(tmp_path/"a.csv",[{"x":1}])
    assert json.loads((tmp_path/"a.json").read_text())=={"x":1}
    assert (tmp_path/"a.csv").read_text().splitlines()==["x","1"]


def test_configuraciones_solo_difieren_en_replicas():
    dev = cargar_configuracion("config/dev.json")
    oficial = cargar_configuracion("config/oficial.json")
    assert dev["replicas"] == 1000
    assert oficial["replicas"] == 50000
    assert {k: v for k, v in dev.items() if k != "replicas"} == {
        k: v for k, v in oficial.items() if k != "replicas"
    }


@pytest.mark.parametrize("clave,valor", [
    ("replicas", True), ("replicas", 1), ("replicas", 2.5),
    ("semilla_base", 0), ("gamma_forma", .5), ("gamma_escala", 0),
    ("horizonte_anios", -1), ("tasa_siniestros", "20"),
    ("tasa_fija", 60000), ("exponente_b", 0), ("coeficiente_a", -1),
    ("alfa", 0), ("nivel_confianza", 1), ("modulo", 10),
    ("muestra_validacion", 10), ("capitales", []),
    ("capitales", [1, 0]), ("capitales", [0, 0]), ("capitales", [False]),
    ("capitales", [float("inf")]), ("continuar_posruina", 1),
])
def test_configuracion_parametros_invalidos(tmp_path, clave, valor):
    config = cargar_configuracion("config/dev.json")
    config[clave] = valor
    ruta = tmp_path / "invalida.json"
    ruta.write_text(json.dumps(config), encoding="utf-8")
    with pytest.raises(ValueError):
        cargar_configuracion(ruta)


@pytest.mark.parametrize("texto", ["null", "[]", "{", "true"])
def test_documento_json_invalido(tmp_path, texto):
    ruta = tmp_path / "invalida.json"
    ruta.write_text(texto, encoding="utf-8")
    with pytest.raises(ValueError):
        cargar_configuracion(ruta)


def test_serializacion_anidada_y_numeros(tmp_path):
    @dataclass(frozen=True)
    class Dato:
        capital: float | None
        muestra: tuple

    dato = Dato(None, (np.int64(2), np.float64(.5), np.array([1., 2.])))
    assert normalizar(dato) == {"capital": None, "muestra": [2, .5, [1., 2.]]}
    guardar_json(tmp_path / "dato.json", dato)
    assert json.loads((tmp_path / "dato.json").read_text())["capital"] is None
    guardar_csv(tmp_path / "dato.csv", [dato, {"extra": "texto"}])
    with (tmp_path / "dato.csv").open(encoding="utf-8", newline="") as archivo:
        filas = list(csv.DictReader(archivo))
    assert filas[0]["capital"] == ""
    assert json.loads(filas[0]["muestra"]) == [2, .5, [1., 2.]]
    assert filas[1]["extra"] == "texto"


@pytest.mark.parametrize("valor", [float("nan"), float("inf"), np.float64("nan")])
def test_rechaza_numeros_no_finitos_sin_sobrescribir(tmp_path, valor):
    ruta = tmp_path / "datos.json"
    ruta.write_text("original", encoding="utf-8")
    with pytest.raises(ValueError, match="finitos"):
        guardar_json(ruta, {"x": valor})
    assert ruta.read_text() == "original"
    with pytest.raises(ValueError):
        guardar_csv(tmp_path / "datos.csv", [{"x": valor}])
    assert not (tmp_path / "datos.csv").exists()


@pytest.mark.parametrize("filas", [[], [{}], [None], [1]])
def test_csv_vacio_o_invalido(tmp_path, filas):
    with pytest.raises(ValueError):
        guardar_csv(tmp_path / "vacio.csv", filas)
    assert not (tmp_path / "vacio.csv").exists()


def test_metadatos_identifican_corrida_y_configuracion():
    config = cargar_configuracion("config/dev.json")
    a = metadatos(config, configuracion="config/dev.json")
    b = metadatos(dict(config), configuracion="config/dev.json", tipo_ejecucion="oficial")
    assert a["tipo_ejecucion"] == "piloto"
    assert b["tipo_ejecucion"] == "oficial"
    assert a["replicas"] == 1000
    assert a["configuracion"]["ruta"].endswith("dev.json")
    assert len(a["configuracion"]["sha256_parametros"]) == 64
    assert a["configuracion"]["sha256_parametros"] == b["configuracion"]["sha256_parametros"]
    with pytest.raises(ValueError, match="Tipo"):
        metadatos(config, tipo_ejecucion="desconocido")
