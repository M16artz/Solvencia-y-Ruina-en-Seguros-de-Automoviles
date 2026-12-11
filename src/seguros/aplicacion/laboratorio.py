"""Casos de uso interactivos. No depende de HTTP, Pydantic ni del frontend."""
from dataclasses import asdict
from pathlib import Path
from threading import BoundedSemaphore, Lock
from collections import OrderedDict
from time import perf_counter
from types import SimpleNamespace
from uuid import uuid4
from bisect import bisect_right
import json
import math

from seguros.aleatoriedad.lcg import LCG, MULTIPLICADOR, MODULO, PERIODO
from seguros.aleatoriedad.validacion import validar_lcg
from seguros.distribuciones.exponencial import DistribucionExponencial
from seguros.distribuciones.gamma import DistribucionGamma
from seguros.distribuciones.validacion import validar_distribucion
from seguros.dominio.modelos import prima_pura
from seguros.dominio.politicas import PoliticaPrimaFija, PoliticaPrimaVariable
from seguros.simulacion.motor import MotorSimulacion
from seguros.aleatoriedad.semillas import PresupuestoSemillas, crear_subflujo
from seguros.experimentacion.barrido import (
    UNIFORMES_POR_REPLICA, barrer_capital, intervalo_wilson, _capital_optimo, _construir_politica,
)
from seguros.aplicacion.casos_uso import parametros, escenarios
from seguros.infraestructura.configuracion import cargar_configuracion
from seguros.infraestructura.exportadores import normalizar, metadatos

RAIZ = Path(__file__).resolve().parents[3]
ADVERTENCIAS = [
    "Escenario sintético; parámetros A/B calibrados por De Vylder (ruina última, ajuste potencial aproximado; distinto del horizonte de 5 años).",
    "Capital óptimo conservador pendiente del módulo de análisis de Cael.",
    "Óptimo puntual restringido a la malla, con criterio vigente p <= umbral.",
    "Cero ruinas observadas no demuestra riesgo nulo.",
]


# Malla fija de la historia guiada: mismos flujos que barrer_capital con esta malla y N.
CAPITALES_HISTORIA = [10000.0 * i for i in range(12)]
REPLICAS_HISTORIA = 500
EMPAREJAMIENTO_HISTORIA = (
    "Subflujo (capital de malla, réplica) idéntico al barrido; fija y variable comparten flujo. "
    "Un capital fuera de malla usa el flujo del capital de malla inferior con su propia reserva inicial."
)


def eventos_trayectoria(resultado, capital):
    """Contabilidad por evento de una trayectoria registrada por el motor."""
    eventos = []
    primas = siniestros = 0.0
    cantidad = 0
    minimo = capital
    anterior = None
    for punto in resultado.trayectoria:
        aplicada = anterior.tasa_prima if anterior else punto.tasa_prima
        ingreso = aplicada * (punto.tiempo - anterior.tiempo) if anterior else 0.0
        antes = anterior.reserva + ingreso if anterior else punto.reserva
        monto = antes - punto.reserva if punto.evento == "siniestro" else 0.0
        primas += ingreso
        siniestros += monto
        cantidad += punto.evento == "siniestro"
        minimo = min(minimo, punto.reserva)
        eventos.append(dict(**asdict(punto), reserva_anterior=antes, monto=monto,
            tasa_aplicada=aplicada, primas_acumuladas=primas, siniestros_acumulados=siniestros,
            cantidad_siniestros=cantidad, capital_minimo=minimo,
            tiempo_ruina=resultado.tiempo_ruina if resultado.tiempo_ruina is not None and resultado.tiempo_ruina <= punto.tiempo else None))
        anterior = punto
    return eventos


class NoDisponible(Exception):
    pass


class Ocupado(Exception):
    pass


class RegistroUniformes:
    """Decorador del protocolo existente; observa las lecturas del motor real."""
    def __init__(self, semilla):
        self.generador = LCG(semilla)
        self.valores = []

    def siguiente(self):
        valor = self.generador.siguiente()
        self.valores.append(valor)
        if len(self.valores) > 100_000:
            raise ValueError("Límite operativo de uniformes alcanzado; no se devuelve una muestra parcial")
        return valor

    def generar(self, cantidad):
        return [self.siguiente() for _ in range(cantidad)]


class Laboratorio:
    def __init__(self, raiz=RAIZ):
        self.raiz = Path(raiz)
        self._memoria = OrderedDict()
        self._lock = Lock()
        self._cpu = BoundedSemaphore(1)
        self._historia = OrderedDict()

    def configuracion(self, modo="dev"):
        return cargar_configuracion(self.raiz / "config" / ("oficial.json" if modo == "official" else "dev.json"))

    def envolver(self, resultado, config=None, *, origen="motor Python", clasificacion="didactico", identificador=None, advertencias=()):
        c = config or self.configuracion()
        meta = metadatos(c)
        return normalizar(dict(
            id=identificador or uuid4().hex, estado="disponible", clasificacion=clasificacion,
            configuracion=c, semilla=c["semilla_base"], horizonte=c["horizonte_anios"],
            replicas=c.get("replicas"), unidades={"capital": "USD", "tiempo": "años", "tasa": "USD/año"},
            procedencia=origen, commit=meta["commit"], cambios_locales=meta["cambios_locales"],
            fecha=meta["fecha"], advertencias=[*ADVERTENCIAS, *advertencias], resultados=resultado,
        ))

    def secuencia(self, semilla, cantidad, desplazamiento=0):
        rng = LCG(semilla)
        rng.saltar(desplazamiento)
        pasos = []
        for _ in range(cantidad):
            anterior = rng.estado
            uniforme = rng.siguiente()
            pasos.append(dict(anterior=anterior, siguiente=rng.estado, uniforme=uniforme))
        c = dict(self.configuracion(), semilla_base=semilla, replicas=1)
        return self.envolver(dict(pasos=pasos, multiplicador=MULTIPLICADOR, modulo=MODULO, periodo=PERIODO, desplazamiento=desplazamiento), c)

    def validar(self, semilla, cantidad, alfa):
        c = dict(self.configuracion(), semilla_base=semilla, muestra_validacion=cantidad, replicas=1)
        resultado = validar_lcg(LCG(semilla).generar(cantidad), alfa=alfa, clases=20)
        return self.envolver(resultado, c, advertencias=["No rechazar H0 no demuestra aleatoriedad ni independencia absoluta."])

    def distribucion(self, tipo, semilla, cantidad, tasa, forma, escala, traza=False):
        if tipo == "gamma" and traza:
            raise NoDisponible("Trazado Gamma pendiente: el contrato actual no expone candidatos ni criterios. Requiere un observador autorizado en el módulo científico.")
        rng = RegistroUniformes(semilla)
        dist = DistribucionExponencial(tasa, rng) if tipo == "exponential" else DistribucionGamma(forma, escala, rng)
        reporte = validar_distribucion(dist, cantidad)
        # Esta aproximación está pendiente de revisión científica: no se publica como precisión validada.
        reporte.pop("error_estandar_varianza", None)
        reporte["traza"] = [dict(uniforme=u, tiempo=t) for u, t in zip(rng.valores, reporte["muestra"])] if tipo == "exponential" else []
        reporte["supervivencia"] = [math.exp(-tasa*x) for x in reporte["x"]] if tipo == "exponential" else []
        reporte["constante_m"] = getattr(dist, "constante_m", None)
        propuesta = DistribucionExponencial(1/(forma*escala), rng) if tipo == "gamma" else None
        reporte["propuesta"] = [propuesta.densidad_teorica(x) for x in reporte["x"]] if propuesta else []
        reporte["envolvente"] = [dist.constante_m*g for g in reporte["propuesta"]] if propuesta else []
        c = dict(self.configuracion(), semilla_base=semilla, tasa_siniestros=tasa, gamma_forma=forma, gamma_escala=escala, replicas=1)
        return self.envolver(reporte, c, advertencias=["Error estándar de varianza omitido: aproximación normal pendiente de revisión por Katheryn."])

    def trayectoria(self, semilla, capital, comparar=True, politica="fija"):
        c = dict(self.configuracion(), semilla_base=semilla, capitales=[capital], replicas=1)
        p = parametros(c, capital)
        pura = prima_pura(p)
        politicas = {"fija": PoliticaPrimaFija(c["tasa_fija"]), "variable": PoliticaPrimaVariable(c["coeficiente_a"], c["exponente_b"], pura)}
        series = []
        for nombre, pol in politicas.items():
            if not comparar and nombre != politica:
                continue
            resultado = MotorSimulacion().simular(p, pol, RegistroUniformes(semilla), registrar_trayectoria=True)
            series.append(dict(politica=nombre, resultado=asdict(resultado), eventos=eventos_trayectoria(resultado, capital)))
        return self.envolver(dict(series=series, emparejamiento="Mismo flujo LCG y siniestros compartidos: el muestreo no depende de la política."), c)

    def actuarial(self, capital):
        c = self.configuracion()
        pura = prima_pura(parametros(c, capital))
        fija = PoliticaPrimaFija(c["tasa_fija"])
        variable = PoliticaPrimaVariable(c["coeficiente_a"], c["exponente_b"], pura)
        reservas = sorted(set([0., capital, *map(float, c["capitales"])]))
        return self.envolver(dict(prima_pura=pura, tasa_fija=fija.calcular_tasa(capital, 1), tasa_variable=variable.calcular_tasa(capital, 1), recargo_fijo=c["tasa_fija"]/pura-1, reservas=reservas, tasas_fijas=[fija.calcular_tasa(r, 1) for r in reservas], tasas_variables=[variable.calcular_tasa(r, 1) for r in reservas]), dict(c, capitales=[capital], replicas=1))

    def monte_carlo(self, semilla, replicas, capitales):
        if not self._cpu.acquire(blocking=False):
            raise Ocupado("Ya hay un experimento en ejecución. Espera su finalización.")
        try:
            c = dict(self.configuracion(), semilla_base=semilla, replicas=replicas, capitales=capitales)
            inicio = perf_counter()
            # Malla completa y parámetros comunes construidos por el caso de uso existente.
            resultado = barrer_capital(escenarios(c), nivel_confianza=c["nivel_confianza"], umbral_ruina=c["umbral_ruina"])
            datos = self.envolver(dict(barrido=asdict(resultado), segundos=perf_counter()-inicio), c)
            with self._lock:
                self._memoria[datos["id"]] = datos
                while len(self._memoria) > 12:
                    self._memoria.popitem(last=False)
            return datos
        finally:
            self._cpu.release()

    def _config_historia(self, semilla):
        return dict(self.configuracion(), semilla_base=semilla, replicas=REPLICAS_HISTORIA, capitales=CAPITALES_HISTORIA)

    @staticmethod
    def _presupuesto_historia():
        return PresupuestoSemillas(len(CAPITALES_HISTORIA), REPLICAS_HISTORIA, UNIFORMES_POR_REPLICA)

    def historia_barrido(self, semilla):
        """Malla de la historia con el detalle por réplica que barrer_capital no conserva."""
        with self._lock:
            if semilla in self._historia:
                self._historia.move_to_end(semilla)
                return self._historia[semilla]
        if not self._cpu.acquire(blocking=False):
            raise Ocupado("Ya hay un experimento en ejecución. Espera su finalización.")
        try:
            c = self._config_historia(semilla)
            presupuesto = self._presupuesto_historia()
            motor = MotorSimulacion()
            inicio = perf_counter()
            politicas = {}
            for escenario in escenarios(c):
                politica = _construir_politica(escenario)
                capital = float(escenario.parametros.capital_inicial)
                indice = CAPITALES_HISTORIA.index(capital)
                futuros = []
                for replica in range(REPLICAS_HISTORIA):
                    r = motor.simular(escenario.parametros, politica, crear_subflujo(semilla, indice, replica, presupuesto))
                    futuros.append(dict(ruina=r.hubo_ruina, tiempo_ruina=r.tiempo_ruina, capital_final=r.capital_final,
                                        prima_media_anual=r.total_primas / c["horizonte_anios"]))
                ruinas = sum(f["ruina"] for f in futuros)
                ic_inferior, ic_superior = intervalo_wilson(ruinas, REPLICAS_HISTORIA, c["nivel_confianza"])
                politicas.setdefault(escenario.tipo_politica, []).append(dict(
                    capital=capital, ruinas=ruinas, probabilidad_ruina=ruinas / REPLICAS_HISTORIA,
                    ic_inferior=ic_inferior, ic_superior=ic_superior, futuros=futuros))
            salida = [dict(politica=nombre, capitales=puntos, capital_optimo=_capital_optimo(
                [SimpleNamespace(capital_inicial=p["capital"], probabilidad_ruina=p["probabilidad_ruina"]) for p in puntos],
                c["umbral_ruina"])) for nombre, puntos in sorted(politicas.items())]
            datos = self.envolver(dict(capitales=CAPITALES_HISTORIA, umbral_ruina=c["umbral_ruina"],
                nivel_confianza=c["nivel_confianza"], emparejamiento=EMPAREJAMIENTO_HISTORIA,
                politicas=salida, segundos=perf_counter() - inicio), c)
            with self._lock:
                self._historia[semilla] = datos
                while len(self._historia) > 4:
                    self._historia.popitem(last=False)
            return datos
        finally:
            self._cpu.release()

    def historia_futuros(self, semilla, capital, politicas, replicas):
        """Trayectorias completas de réplicas concretas, con los flujos de historia_barrido."""
        c = self._config_historia(semilla)
        presupuesto = self._presupuesto_historia()
        indice = max(0, bisect_right(CAPITALES_HISTORIA, capital) - 1)
        motor = MotorSimulacion()
        futuros = []
        for escenario in escenarios(dict(c, capitales=[capital])):
            if escenario.tipo_politica not in politicas:
                continue
            politica = _construir_politica(escenario)
            for replica in replicas:
                r = motor.simular(escenario.parametros, politica, crear_subflujo(semilla, indice, replica, presupuesto), registrar_trayectoria=True)
                futuros.append(dict(replica=replica, politica=escenario.tipo_politica, ruina=r.hubo_ruina,
                    tiempo_ruina=r.tiempo_ruina, capital_final=r.capital_final,
                    primas_por_anio=[p.tasa_prima for p in r.trayectoria if p.evento in ("inicio", "cambio_anio")],
                    eventos=eventos_trayectoria(r, capital)))
        return self.envolver(dict(capital=capital, capital_malla=CAPITALES_HISTORIA[indice], indice_malla=indice,
            emparejamiento=EMPAREJAMIENTO_HISTORIA, futuros=futuros), c)

    def archivos(self):
        return {f"archivo-{p.parent.parent.name}": p for p in sorted((self.raiz / "resultados").glob("*/tablas/barrido.json"))}

    def experimento(self, identificador):
        with self._lock:
            if identificador in self._memoria:
                return self._memoria[identificador]
        ruta = self.archivos().get(identificador)
        if ruta is None:
            raise KeyError(identificador)
        datos = json.loads(ruta.read_text(encoding="utf-8"))
        meta = datos.get("metadatos", {})
        c = meta.get("parametros")
        if not isinstance(c, dict):
            raise NoDisponible("Archivo sin configuración trazable: no se publica como experimento.")
        # No se atribuye al árbol actual el commit o fecha del archivo guardado.
        salida = self.envolver(dict(barrido=datos["resultado"], segundos=meta.get("segundos_simulacion", 0)), c, identificador=identificador, origen=ruta.relative_to(self.raiz).as_posix(), clasificacion="oficial" if meta.get("tipo_ejecucion") == "oficial" else "piloto", advertencias=meta.get("limitaciones", []))
        for clave in ("commit", "cambios_locales", "fecha"):
            salida[clave] = meta.get(clave)
        return salida

    def listar(self):
        campos = ("id", "clasificacion", "replicas", "semilla", "procedencia")
        with self._lock:
            # Copiar valores, no IDs que otra petición puede expulsar al liberar el lock.
            elementos = [{k: e[k] for k in campos} for e in reversed(self._memoria.values())]
        for identificador in self.archivos():
            try:
                e = self.experimento(identificador)
                elementos.append({k: e[k] for k in campos})
            except NoDisponible:
                continue
        return elementos

    def oficial(self):
        for e in self.listar():
            if e["clasificacion"] == "oficial":
                datos = self.experimento(e["id"])
                if datos["configuracion"] == self.configuracion("official"):
                    return datos
        raise NoDisponible("No hay resultados oficiales con configuración oficial verificable. Los pilotos no son resultados oficiales.")

    def validaciones_guardadas(self, oficial=False):
        for ruta in reversed(sorted((self.raiz / "resultados").glob("*/validaciones/lcg.json"))):
            archivo = json.loads(ruta.read_text(encoding="utf-8"))
            meta = archivo.get("metadatos", {})
            c = meta.get("parametros")
            es_oficial = meta.get("tipo_ejecucion") == "oficial"
            if not isinstance(c, dict) or (oficial and (not es_oficial or c != self.configuracion("official"))):
                continue
            salida = self.envolver([prueba for reporte in archivo["reportes"] for prueba in reporte], c,
                origen=ruta.relative_to(self.raiz).as_posix(), clasificacion="oficial" if es_oficial else "piloto",
                advertencias=["Resultados guardados; cada contraste conserva su propio nivel alfa. No rechazar H0 no demuestra aleatoriedad."])
            for clave in ("commit", "cambios_locales", "fecha"):
                salida[clave] = meta.get(clave)
            return salida
        raise NoDisponible("No hay validaciones oficiales guardadas con procedencia verificable." if oficial else "No hay validaciones guardadas; ejecuta los contrastes en modo didáctico.")
