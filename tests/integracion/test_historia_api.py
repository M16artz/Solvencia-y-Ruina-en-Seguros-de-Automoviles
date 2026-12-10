"""Contrato HTTP de la historia guiada: mismos flujos que el barrido real."""
import json
import pytest
from fastapi.testclient import TestClient
from seguros.presentacion.api.app import app, laboratorio
from seguros.aplicacion.laboratorio import Laboratorio
from seguros.aplicacion.casos_uso import escenarios
from seguros.experimentacion.barrido import barrer_capital

MALLA = [10000.0 * i for i in range(12)]


@pytest.fixture(scope="module")
def cliente():
    lab = Laboratorio()
    app.dependency_overrides[laboratorio] = lambda: lab
    with TestClient(app, raise_server_exceptions=False) as client:
        yield client, lab
    app.dependency_overrides.clear()


@pytest.fixture(scope="module")
def historia(cliente):
    client, _ = cliente
    r = client.post('/api/v1/historia/barrido', json={'semilla': 12345})
    assert r.status_code == 200, r.text
    return r.json()


@pytest.fixture(scope="module")
def esperado(cliente):
    _, lab = cliente
    c = dict(lab.configuracion(), semilla_base=12345, replicas=500, capitales=MALLA)
    return barrer_capital(escenarios(c), nivel_confianza=c["nivel_confianza"], umbral_ruina=c["umbral_ruina"])


def por_politica(historia):
    return {p['politica']: p for p in historia['resultados']['politicas']}


def test_barrido_envoltorio(historia):
    assert historia['estado'] == 'disponible'
    assert historia['clasificacion'] == 'didactico'
    assert historia['semilla'] == 12345
    assert historia['replicas'] == 500
    assert historia['horizonte'] == 5
    assert historia['configuracion']['capitales'] == MALLA
    assert historia['resultados']['capitales'] == MALLA
    for clave in ('id', 'unidades', 'procedencia', 'commit', 'cambios_locales', 'fecha', 'advertencias'):
        assert clave in historia
    json.dumps(historia, allow_nan=False)


def test_barrido_igual_a_barrer_capital(historia, esperado):
    politicas = por_politica(historia)
    assert set(politicas) == {'fija', 'variable'}
    for r in esperado.resultados:
        punto = next(p for p in politicas[r.politica_primas]['capitales'] if p['capital'] == r.capital_inicial)
        assert punto['ruinas'] == r.cantidad_ruinas
        assert punto['probabilidad_ruina'] == r.probabilidad_ruina
        assert [punto['ic_inferior'], punto['ic_superior']] == [r.ic_inferior, r.ic_superior]
        assert len(punto['futuros']) == 500
        assert sum(f['ruina'] for f in punto['futuros']) == r.cantidad_ruinas
        assert [f['capital_final'] for f in punto['futuros']] == list(r.capitales_finales)
        assert all((f['tiempo_ruina'] is not None) == f['ruina'] for f in punto['futuros'])
    for politica, optimo in esperado.capitales_optimos['por_politica'].items():
        assert politicas[politica]['capital_optimo'] == optimo
    assert historia['resultados']['umbral_ruina'] == esperado.capitales_optimos['umbral_ruina']


def test_barrido_en_memoria(cliente, historia):
    client, lab = cliente
    assert 12345 in lab._historia
    assert client.post('/api/v1/historia/barrido', json={'semilla': 12345}).json() == historia


@pytest.mark.parametrize('capital', [0, 30000, 110000])
def test_futuros_coinciden_con_barrido(cliente, historia, capital):
    client, _ = cliente
    replicas = [0, 7, 123, 499]
    r = client.post('/api/v1/historia/futuros', json={'semilla': 12345, 'capital': capital, 'politicas': ['fija', 'variable'], 'replicas': replicas})
    assert r.status_code == 200, r.text
    datos = r.json()
    assert datos['clasificacion'] == 'didactico'
    res = datos['resultados']
    assert res['capital'] == capital and res['capital_malla'] == capital
    assert res['indice_malla'] == MALLA.index(capital)
    politicas = por_politica(historia)
    assert len(res['futuros']) == 8
    for f in res['futuros']:
        punto = next(p for p in politicas[f['politica']]['capitales'] if p['capital'] == capital)
        ref = punto['futuros'][f['replica']]
        assert (f['ruina'], f['tiempo_ruina'], f['capital_final']) == (ref['ruina'], ref['tiempo_ruina'], ref['capital_final'])
        assert sum(f['primas_por_anio']) / 5 == pytest.approx(ref['prima_media_anual'])
        assert f['eventos'][0]['evento'] == 'inicio' and f['eventos'][-1]['evento'] == 'fin'
        assert f['eventos'][-1]['reserva'] == f['capital_final']


def test_futuros_fuera_de_malla_usan_flujo_inferior(cliente):
    client, _ = cliente
    body = {'semilla': 12345, 'politicas': ['fija'], 'replicas': [3, 42]}
    malla = client.post('/api/v1/historia/futuros', json=dict(body, capital=30000)).json()['resultados']
    tipeado = client.post('/api/v1/historia/futuros', json=dict(body, capital=35000)).json()['resultados']
    assert tipeado['capital'] == 35000
    assert tipeado['capital_malla'] == 30000 and tipeado['indice_malla'] == 3
    for a, b in zip(malla['futuros'], tipeado['futuros']):
        assert a['replica'] == b['replica']
        siniestros = lambda f: [e for e in f['eventos'] if e['evento'] == 'siniestro']
        assert [e['tiempo'] for e in siniestros(a)] == [e['tiempo'] for e in siniestros(b)]
        assert [e['monto'] for e in siniestros(b)] == pytest.approx([e['monto'] for e in siniestros(a)])
        assert b['eventos'][0]['reserva'] == 35000
        assert b['capital_final'] == pytest.approx(a['capital_final'] + 5000)


@pytest.mark.parametrize('ruta,body', [
    ('futuros', {'capital': 150000, 'politicas': ['fija'], 'replicas': [0]}),
    ('futuros', {'capital': -1, 'politicas': ['fija'], 'replicas': [0]}),
    ('futuros', {'capital': 0, 'politicas': [], 'replicas': [0]}),
    ('futuros', {'capital': 0, 'politicas': ['fija', 'fija'], 'replicas': [0]}),
    ('futuros', {'capital': 0, 'politicas': ['mixta'], 'replicas': [0]}),
    ('futuros', {'capital': 0, 'politicas': ['fija'], 'replicas': [1, 1]}),
    ('futuros', {'capital': 0, 'politicas': ['fija'], 'replicas': []}),
    ('futuros', {'capital': 0, 'politicas': ['fija'], 'replicas': list(range(101))}),
    ('futuros', {'capital': 0, 'politicas': ['fija'], 'replicas': [500]}),
    ('futuros', {'capital': True, 'politicas': ['fija'], 'replicas': [0]}),
    ('barrido', {'semilla': 0}),
    ('barrido', {'semilla': True}),
    ('barrido', {'inventado': 1}),
])
def test_validaciones_no_tocan_memoria(cliente, ruta, body):
    client, lab = cliente
    antes = list(lab._historia)
    r = client.post('/api/v1/historia/' + ruta, json=body)
    assert r.status_code == 422
    assert r.json()['estado'] == 'error'
    assert list(lab._historia) == antes


def test_barrido_ocupado(cliente):
    client, lab = cliente
    lab._cpu.acquire()
    try:
        r = client.post('/api/v1/historia/barrido', json={'semilla': 777})
        assert r.status_code == 503
        assert r.json()['estado'] == 'ocupado'
    finally:
        lab._cpu.release()
    assert 777 not in lab._historia
