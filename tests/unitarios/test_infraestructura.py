import json
import pytest
from seguros.infraestructura.configuracion import cargar_configuracion
from seguros.infraestructura.exportadores import guardar_json,guardar_csv

def test_config(tmp_path):
    c=cargar_configuracion("config/dev.json"); assert c["replicas"]==1000
    for clave in ("gamma_forma","semilla_base"):
        malo=dict(c); malo[clave]=None; p=tmp_path/"mal.json"; p.write_text(json.dumps(malo))
        with pytest.raises(ValueError): cargar_configuracion(p)

def test_exportacion(tmp_path):
    guardar_json(tmp_path/"a.json",{"x":1}); guardar_csv(tmp_path/"a.csv",[{"x":1}])
    assert json.loads((tmp_path/"a.json").read_text())=={"x":1}
    assert (tmp_path/"a.csv").read_text().splitlines()==["x","1"]
