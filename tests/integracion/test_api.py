"""Contratos HTTP con el motor real; no reemplazan las pruebas científicas."""
import json
import pytest
from fastapi.testclient import TestClient
from seguros.presentacion.api.app import app, laboratorio
from seguros.aplicacion.laboratorio import Laboratorio
from seguros.aleatoriedad.lcg import LCG
from seguros.simulacion.motor import MotorSimulacion
from seguros.dominio.politicas import PoliticaPrimaFija
from seguros.aplicacion.casos_uso import parametros

@pytest.fixture
def cliente():
    lab = Laboratorio()
    app.dependency_overrides[laboratorio] = lambda: lab
    with TestClient(app, raise_server_exceptions=False) as client:
        yield client, lab
    app.dependency_overrides.clear()

def test_salud_configuracion_y_contratos(cliente):
    client, lab = cliente
    assert client.get('/api/v1/health').json()['estado'] == 'ok'
    assert client.get('/api/v1/config/official').json()['replicas'] == 50000
    assert client.get('/api/v1/config/dev').json()['replicas'] == 1000
    assert client.get('/api/v1/system').status_code == 200
    schema = client.get('/openapi.json').json()
    assert '/api/v1/simulation/compare' in schema['paths']
    assert schema['components']['schemas']['MonteCarloSolicitud']['properties']['replicas']['maximum'] == 500

def test_lcg_reproducible_y_continuacion(cliente):
    client, _ = cliente
    a = client.post('/api/v1/random/sequence', json={'semilla': 12345, 'cantidad': 3}).json()
    b = client.post('/api/v1/random/sequence', json={'semilla': 12345, 'cantidad': 2, 'desplazamiento': 3}).json()
    esperados = LCG(12345).generar(5)
    assert [p['uniforme'] for p in a['resultados']['pasos'] + b['resultados']['pasos']] == esperados
    assert a['clasificacion'] == 'didactico'
    assert a['semilla'] == 12345

@pytest.mark.parametrize('ruta,body', [
    ('random/sequence', {'semilla': 0}), ('random/sequence', {'semilla': True}),
    ('random/sequence', {'cantidad': 2001}), ('random/sequence', {'desplazamiento': -1}),
    ('random/validate', {'cantidad': 5}), ('distributions/gamma', {'forma': 0.5}),
    ('distributions/exponential', {'tasa': 0}), ('monte-carlo/run', {'replicas': 501}),
    ('monte-carlo/run', {'capitales': [10, 0]}), ('monte-carlo/run', {'capitales': [0, 0]}),
    ('simulation/trajectory', {'capital': -1}), ('random/sequence', {'inventado': 1}),
    ('simulation/trajectory', {'capital': True}), ('distributions/gamma', {'forma': True}),
])
def test_validaciones_y_limites(cliente, ruta, body):
    client, _ = cliente
    response = client.post('/api/v1/' + ruta, json=body)
    assert response.status_code == 422
    assert response.json()['estado'] == 'error'
    assert 'mensaje' in response.json()

@pytest.mark.parametrize('tipo', ['exponential', 'gamma'])
def test_distribuciones_reales(cliente, tipo):
    client, _ = cliente
    a = client.post('/api/v1/distributions/' + tipo, json={'cantidad': 100}).json()
    b = client.post('/api/v1/distributions/' + tipo, json={'cantidad': 100}).json()
    assert a['resultados'] == b['resultados']
    assert len(a['resultados']['muestra']) == 100
    assert 'error_estandar_varianza' not in a['resultados']
    if tipo == 'exponential':
        import math
        paso = a['resultados']['traza'][0]
        assert paso['tiempo'] == -math.log(paso['uniforme'])/20

def test_gamma_no_inventa_trazas(cliente):
    client, _ = cliente
    r = client.post('/api/v1/distributions/gamma/trace', json={})
    assert r.status_code == 501
    assert r.json()['estado'] == 'pendiente'

def test_json_no_finito_y_documentacion_offline(cliente):
    client, _ = cliente
    for valor in ('NaN', 'Infinity', '-Infinity'):
        r = client.post('/api/v1/actuarial/evaluate', content='{"capital":'+valor+'}', headers={'content-type':'application/json'})
        assert r.status_code == 422
        json.dumps(r.json(), allow_nan=False)
    docs = client.get('/docs')
    assert docs.status_code == 200
    assert 'cdn.jsdelivr' not in docs.text and 'unpkg' not in docs.text
    assert "fetch('/openapi.json')" in docs.text

def test_trayectoria_equivalente_motor_y_comparacion(cliente):
    client, lab = cliente
    r = client.post('/api/v1/simulation/compare', json={'capital': 0, 'semilla': 12345})
    assert r.status_code == 200, r.text
    datos = r.json()
    fija, variable = datos['resultados']['series']
    esperado = MotorSimulacion().simular(parametros(lab.configuracion(), 0), PoliticaPrimaFija(72000), LCG(12345), registrar_trayectoria=True)
    assert fija['resultado']['capital_final'] == esperado.capital_final
    assert fija['resultado']['tiempo_ruina'] == esperado.tiempo_ruina
    assert fija['resultado']['cantidad_siniestros'] == variable['resultado']['cantidad_siniestros']
    assert fija['resultado']['monto_total_siniestros'] == variable['resultado']['monto_total_siniestros']
    assert fija['resultado']['trayectoria'][-1]['tiempo'] == 5

def test_monte_carlo_consulta_convergencia_y_reproducibilidad(cliente):
    client, _ = cliente
    body = {'replicas': 10, 'capitales': [0, 100000]}
    r = client.post('/api/v1/monte-carlo/run', json=body)
    assert r.status_code == 200, r.text
    a = r.json()
    b = client.post('/api/v1/monte-carlo/run', json=body).json()
    assert a['resultados']['barrido'] == b['resultados']['barrido']
    assert client.get('/api/v1/experiments/' + a['id']).json() == a
    conv = client.get('/api/v1/experiments/' + a['id'] + '/convergence').json()
    assert conv['resultados'][0]['puntos'][-1][0] == 10
    assert a['id'] in [e['id'] for e in client.get('/api/v1/experiments').json()]
    assert client.get('/api/v1/experiments/no-existe').status_code == 404
    assert all(r['tiempo_medio_ruina'] is None or r['tiempo_medio_ruina'] >= 0 for r in a['resultados']['barrido']['resultados'])
    json.dumps(a, allow_nan=False)

def test_oficial_ausente_no_es_cero(cliente, tmp_path):
    client, lab = cliente
    lab.archivos = lambda: {}
    r = client.get('/api/v1/results/official')
    assert r.status_code == 503
    assert r.json()['estado'] == 'no_disponible'

def test_experimento_ocupado_y_memoria_acotada(cliente):
    client, lab = cliente
    lab._cpu.acquire()
    try:
        assert client.post('/api/v1/monte-carlo/run', json={'replicas': 2}).status_code == 503
    finally:
        lab._cpu.release()
    for _ in range(13):
        lab.monte_carlo(12345, 2, [0])
    assert len(lab._memoria) == 12

def test_validacion_y_actuarial(cliente):
    client, _ = cliente
    r = client.post('/api/v1/random/validate', json={'cantidad': 1000})
    assert r.status_code == 200, r.text
    assert len(r.json()['resultados']) == 3
    r = client.post('/api/v1/actuarial/evaluate', json={'capital': 0})
    assert r.status_code == 200, r.text
    assert r.json()['resultados']['prima_pura'] == 60000
    assert r.json()['resultados']['tasa_variable'] == 120000

def test_contabilidad_eventos_y_ruina_historica(cliente):
    client, _ = cliente
    r = client.post('/api/v1/simulation/compare', json={'capital': 0, 'semilla': 6})
    assert r.status_code == 200, r.text
    serie = r.json()['resultados']['series'][0]
    eventos = serie['eventos']
    assert eventos[-1]['reserva'] > 0
    assert eventos[-1]['tiempo_ruina'] == serie['resultado']['tiempo_ruina']
    assert eventos[-1]['tiempo_ruina'] == pytest.approx(3.089422067742038)
    assert eventos[-1]['primas_acumuladas'] == pytest.approx(serie['resultado']['total_primas'])
    assert eventos[-1]['siniestros_acumulados'] == pytest.approx(serie['resultado']['monto_total_siniestros'])
    for evento in eventos:
        assert evento['reserva_anterior'] - evento['monto'] == pytest.approx(evento['reserva'])
        assert evento['primas_acumuladas'] - evento['siniestros_acumulados'] == pytest.approx(evento['reserva'])

def test_validaciones_guardadas_no_ejecutan_motor(cliente, monkeypatch):
    client, lab = cliente
    def prohibido(*args, **kwargs):
        raise AssertionError('No debe generar una muestra al consultar el archivo')
    monkeypatch.setattr(lab, 'validar', prohibido)
    r = client.get('/api/v1/validation')
    # El checkout puede no contener artefactos ignorados en Git.
    assert r.status_code in (200, 503)
    if r.status_code == 200:
        assert r.json()['clasificacion'] == 'piloto'
        assert r.json()['procedencia'].endswith('/lcg.json')
    assert client.get('/api/v1/validation?modo=official').status_code == 503

def test_fallo_ejecucion_es_explicito(cliente, monkeypatch):
    client, lab = cliente
    def fallar(*args, **kwargs):
        raise RuntimeError('fallo de prueba')
    monkeypatch.setattr(lab, 'secuencia', fallar)
    r = client.post('/api/v1/random/sequence', json={})
    assert r.status_code == 500
    assert r.json()['estado'] == 'error'

def test_listar_sobrevive_eviction_durante_snapshot(cliente, monkeypatch):
    client, lab = cliente
    def resumen(i):
        return dict(id=str(i), clasificacion="didactico", replicas=2, semilla=1, procedencia="probe")
    lab._memoria.update((str(i), resumen(i)) for i in range(12))

    def eviction_entre_snapshot_y_lectura():
        with lab._lock:
            lab._memoria["new"] = resumen("new")
            lab._memoria.popitem(last=False)
        return {}

    monkeypatch.setattr(lab, "archivos", eviction_entre_snapshot_y_lectura)
    response = client.get("/api/v1/experiments")
    assert response.status_code == 200
    assert len(response.json()) == 12
    assert {r["id"] for r in response.json()} == {str(i) for i in range(12)}
