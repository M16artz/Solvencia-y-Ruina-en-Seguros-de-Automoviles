import json

import pytest

from seguros.aleatoriedad.lcg import (
    MODULO,
    PERIODO,
    LCG,
    salto_adelante,
)
from seguros.aleatoriedad.semillas import (
    GeneradorSubflujo,
    PresupuestoSemillas,
    crear_subflujo,
    semilla_subflujo,
)
from seguros.aleatoriedad.validacion import (
    NO_RECHAZA,
    RECHAZA,
    ResultadoPrueba,
    prueba_chi_cuadrado,
    prueba_corridas,
    prueba_kolmogorov_smirnov,
    validar_lcg,
)


# ---------------------------------------------------------------------------
# Generador Park-Miller
# ---------------------------------------------------------------------------

def test_primeros_valores_conocidos_semilla_uno():
    generador = LCG(1)
    assert generador.siguiente() == 48271 / MODULO
    assert generador.siguiente() == 182605794 / MODULO


def test_reproducibilidad_con_misma_semilla():
    primera = LCG(12345).generar(200)
    segunda = LCG(12345).generar(200)
    assert primera == segunda
    assert LCG(12345).generar(5) != LCG(12346).generar(5)


@pytest.mark.parametrize(
    "semilla", [0, -5, 2147483647, 1.5, True, None, "12345", 2147483648]
)
def test_semillas_invalidas_lanzan_value_error(semilla):
    with pytest.raises(ValueError):
        LCG(semilla)


def test_todos_los_valores_estan_estrictamente_en_cero_uno():
    valores = LCG(1).generar(5000)
    assert len(valores) == 5000
    assert all(0.0 < valor < 1.0 for valor in valores)


def test_generar_respeta_cantidad_y_orden():
    generador = LCG(987654)
    secuencia = generador.generar(50)
    assert len(secuencia) == 50
    referencia = LCG(987654)
    assert secuencia == [referencia.siguiente() for _ in range(50)]


def test_generar_cero_devuelve_lista_vacia():
    assert LCG(12345).generar(0) == []


@pytest.mark.parametrize("cantidad", [-1, 1.5, True, None, "3"])
def test_generar_cantidad_invalida_lanza_value_error(cantidad):
    with pytest.raises(ValueError):
        LCG(12345).generar(cantidad)


def test_contador_de_consumo():
    generador = LCG(12345)
    assert generador.consumidos == 0
    generador.siguiente()
    assert generador.consumidos == 1
    generador.generar(5)
    assert generador.consumidos == 6
    generador.saltar(10)
    assert generador.consumidos == 16
    assert generador.siguiente() == LCG(12345).generar(17)[-1]


# ---------------------------------------------------------------------------
# Salto adelante
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("pasos", [0, 1, 2, 10, 12345])
def test_salto_adelante_equivale_a_generacion_secuencial(pasos):
    secuencia = LCG(2024).generar(pasos + 1)
    generador = LCG(2024)
    generador.saltar(pasos)
    assert generador.siguiente() == secuencia[pasos]


def test_salto_adelante_modular_coincide_con_iteracion():
    estado = 12345
    referencia = estado
    for pasos in range(0, 200):
        assert salto_adelante(estado, pasos) == referencia
        referencia = (48271 * referencia) % MODULO


def test_salto_adelante_grande_es_rapido_y_valido():
    generador = LCG(1)
    generador.saltar(PERIODO - 10)
    valor = generador.siguiente()
    assert 0.0 < valor < 1.0


@pytest.mark.parametrize("estado", [0, -1, MODULO, 1.5, True])
def test_salto_adelante_estado_invalido(estado):
    with pytest.raises(ValueError):
        salto_adelante(estado, 1)


@pytest.mark.parametrize("pasos", [-1, 1.5, True, None])
def test_salto_adelante_pasos_invalidos(pasos):
    with pytest.raises(ValueError):
        salto_adelante(1, pasos)


# ---------------------------------------------------------------------------
# Presupuesto y subflujos
# ---------------------------------------------------------------------------

def test_presupuesto_calcula_consumo_y_periodo():
    presupuesto = PresupuestoSemillas(3, 4, 100)
    assert presupuesto.total_subflujos == 12
    assert presupuesto.consumo_maximo == 1200
    assert presupuesto.periodo_disponible == PERIODO
    assert presupuesto.periodo_restante == PERIODO - 1200
    assert presupuesto.fraccion_utilizada == 1200 / PERIODO
    resumen = presupuesto.resumen()
    assert resumen["consumo_maximo"] == 1200
    assert resumen["periodo_disponible"] == PERIODO


@pytest.mark.parametrize(
    "argumentos",
    [
        (0, 1, 10),
        (1, 0, 10),
        (1, 1, 0),
        (-1, 1, 10),
        (1.5, 1, 10),
        (True, 1, 10),
    ],
)
def test_presupuesto_parametros_invalidos(argumentos):
    with pytest.raises(ValueError):
        PresupuestoSemillas(*argumentos)


def test_presupuesto_que_supera_periodo_es_rechazado():
    with pytest.raises(ValueError):
        PresupuestoSemillas(1, 1, PERIODO + 1)
    with pytest.raises(ValueError):
        PresupuestoSemillas(2, 1, PERIODO)
    PresupuestoSemillas(1, 1, PERIODO)


def test_semilla_subflujo_es_determinista_y_en_rango():
    presupuesto = PresupuestoSemillas(3, 4, 50)
    a = semilla_subflujo(12345, 1, 2, presupuesto)
    b = semilla_subflujo(12345, 1, 2, presupuesto)
    assert a == b
    assert 1 <= a <= PERIODO
    assert a != semilla_subflujo(12345, 1, 3, presupuesto)
    assert a != semilla_subflujo(12345, 2, 2, presupuesto)


@pytest.mark.parametrize(
    "escenario,replica",
    [(-1, 0), (3, 0), (0, -1), (0, 4), (1.5, 0), (0, True)],
)
def test_semilla_subflujo_indices_invalidos(escenario, replica):
    presupuesto = PresupuestoSemillas(3, 4, 50)
    with pytest.raises(ValueError):
        semilla_subflujo(12345, escenario, replica, presupuesto)


def test_semilla_subflujo_base_invalida():
    presupuesto = PresupuestoSemillas(1, 1, 10)
    with pytest.raises(ValueError):
        semilla_subflujo(0, 0, 0, presupuesto)


def test_subflujos_reproducen_bloques_contiguos_sin_solapamiento():
    escenarios, replicas, bloque = 3, 2, 5
    presupuesto = PresupuestoSemillas(escenarios, replicas, bloque)
    secuencia_global = LCG(12345).generar(presupuesto.consumo_maximo)
    for escenario in range(escenarios):
        for replica in range(replicas):
            indice = escenario * replicas + replica
            esperado = secuencia_global[indice * bloque : (indice + 1) * bloque]
            subflujo = crear_subflujo(12345, escenario, replica, presupuesto)
            assert subflujo.generar(bloque) == esperado


def test_subflujo_protege_agotamiento_sin_consumo_parcial():
    presupuesto = PresupuestoSemillas(1, 1, 3)
    subflujo = crear_subflujo(12345, 0, 0, presupuesto)
    assert len(subflujo.generar(3)) == 3
    assert subflujo.agotado is True
    assert subflujo.restantes == 0
    with pytest.raises(ValueError):
        subflujo.siguiente()
    assert subflujo.consumidos == 3

    otro = crear_subflujo(12345, 0, 0, presupuesto)
    with pytest.raises(ValueError):
        otro.generar(4)
    assert otro.consumidos == 0

    otro.generar(2)
    with pytest.raises(ValueError):
        otro.generar(2)
    assert otro.consumidos == 2


def test_subflujo_rechaza_limite_mayor_que_periodo():
    with pytest.raises(ValueError):
        GeneradorSubflujo(LCG(12345), PERIODO + 1)
    assert GeneradorSubflujo(LCG(12345), PERIODO).limite == PERIODO


def test_subflujo_rechaza_generador_ya_consumido():
    generador = LCG(12345)
    generador.siguiente()
    with pytest.raises(ValueError):
        GeneradorSubflujo(generador, 10)

    generador_saltado = LCG(12345)
    generador_saltado.saltar(5)
    with pytest.raises(ValueError):
        GeneradorSubflujo(generador_saltado, 10)

    intacto = LCG(12345)
    assert GeneradorSubflujo(intacto, 10).limite == 10


# ---------------------------------------------------------------------------
# Pruebas estadisticas
# ---------------------------------------------------------------------------

def _muestra_uniforme(n=10000):
    return LCG(12345).generar(n)


def test_validar_lcg_devuelve_tres_resultados_validos():
    resultados = validar_lcg(_muestra_uniforme(), alfa=0.05, clases=20)
    assert len(resultados) == 3
    assert [r.nombre for r in resultados] == [
        "Chi-cuadrado",
        "Kolmogorov-Smirnov",
        "Corridas",
    ]
    for resultado in resultados:
        assert isinstance(resultado, ResultadoPrueba)
        assert resultado.alfa == 0.05
        assert 0.0 <= resultado.p_valor <= 1.0
        assert resultado.estadistico == resultado.estadistico  # no NaN
        assert resultado.decision in (NO_RECHAZA, RECHAZA)
        esperada = RECHAZA if resultado.p_valor < resultado.alfa else NO_RECHAZA
        assert resultado.decision == esperada


def test_chi_cuadrado_uniforme_exacto_no_rechaza():
    muestra = [(indice + 0.5) / 20 for indice in range(20) for _ in range(100)]
    resultado = prueba_chi_cuadrado(muestra, alfa=0.05, clases=20)
    assert resultado.estadistico == pytest.approx(0.0)
    assert resultado.p_valor == pytest.approx(1.0)
    assert resultado.decision == NO_RECHAZA


def test_chi_cuadrado_detecta_sesgo():
    resultado = prueba_chi_cuadrado([0.5] * 200, alfa=0.05, clases=20)
    assert resultado.estadistico > 0
    assert resultado.p_valor < 0.05
    assert resultado.decision == RECHAZA


def test_chi_cuadrado_muestra_insuficiente():
    with pytest.raises(ValueError):
        prueba_chi_cuadrado([0.5] * 10, alfa=0.05, clases=20)


def test_kolmogorov_smirnov_uniforme_exacto_no_rechaza():
    n = 1000
    muestra = [(indice + 0.5) / n for indice in range(n)]
    resultado = prueba_kolmogorov_smirnov(muestra, alfa=0.05)
    assert resultado.estadistico == pytest.approx(0.5 / n)
    assert resultado.p_valor > 0.05
    assert resultado.decision == NO_RECHAZA


def test_kolmogorov_smirnov_detecta_desviacion():
    resultado = prueba_kolmogorov_smirnov([0.5] * 200, alfa=0.05)
    assert resultado.estadistico == pytest.approx(0.5)
    assert resultado.p_valor < 0.05
    assert resultado.decision == RECHAZA


def test_corridas_alternante_se_rechaza():
    muestra = [0.1, 0.9] * 500
    resultado = prueba_corridas(muestra, alfa=0.05)
    assert resultado.estadistico > 0
    assert resultado.p_valor < 0.05
    assert resultado.decision == RECHAZA


def test_corridas_agrupada_se_rechaza():
    muestra = [0.1] * 500 + [0.9] * 500
    resultado = prueba_corridas(muestra, alfa=0.05)
    assert resultado.estadistico < 0
    assert resultado.p_valor < 0.05
    assert resultado.decision == RECHAZA


def test_corridas_excluye_empates_y_calcula_estadistico():
    muestra = [0.25, 0.5, 0.75, 0.125, 0.875]
    resultado = prueba_corridas(muestra, alfa=0.05)
    assert resultado.nombre == "Corridas"
    assert resultado.estadistico == pytest.approx(0.6123724356957945)
    assert 0.0 <= resultado.p_valor <= 1.0


def test_corridas_con_corridas_iguales_a_la_esperanza():
    # n1 = n2 = 2 y 3 corridas: media de corridas = 2*2*2/4 + 1 = 3.
    muestra = [0.1, 0.9, 0.8, 0.2]
    resultado = prueba_corridas(muestra, alfa=0.05)
    assert resultado.estadistico == pytest.approx(0.0)
    assert resultado.p_valor == pytest.approx(1.0)
    assert resultado.decision == NO_RECHAZA


def test_corridas_no_aplicable_con_todos_iguales():
    with pytest.raises(ValueError):
        prueba_corridas([0.5] * 10, alfa=0.05)


@pytest.mark.parametrize(
    "muestra",
    [
        [],
        None,
        [0.5, float("nan")],
        [0.5, float("inf")],
        [0.5, 1.2],
        [-0.1, 0.5],
        ["0.5", 0.5],
        [True, 0.5],
    ],
)
def test_validar_lcg_rechaza_muestras_invalidas(muestra):
    with pytest.raises(ValueError):
        validar_lcg(muestra, alfa=0.05, clases=20)


@pytest.mark.parametrize("alfa", [0, 1, -0.1, 1.5, True, "0.05", float("nan")])
def test_validar_lcg_rechaza_alfa_invalido(alfa):
    with pytest.raises(ValueError):
        validar_lcg(_muestra_uniforme(1000), alfa=alfa, clases=20)


@pytest.mark.parametrize("clases", [1, 0, -3, 2.5, True])
def test_validar_lcg_rechaza_clases_invalidas(clases):
    with pytest.raises(ValueError):
        validar_lcg(_muestra_uniforme(1000), alfa=0.05, clases=clases)


def test_resultados_se_serializan_con_normalizar():
    from seguros.infraestructura.exportadores import normalizar

    resultados = validar_lcg(_muestra_uniforme(), alfa=0.05, clases=20)
    datos = normalizar(resultados)
    texto = json.dumps(datos, allow_nan=False)
    recuperado = json.loads(texto)
    assert len(recuperado) == 3
    assert set(recuperado[0]) == {
        "nombre",
        "estadistico",
        "p_valor",
        "alfa",
        "decision",
    }
