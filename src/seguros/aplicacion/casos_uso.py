from pathlib import Path
from time import perf_counter
from seguros.dominio.modelos import ParametrosSimulacion, prima_pura
from seguros.experimentacion.escenario import Escenario
from seguros.infraestructura.exportadores import guardar_json, guardar_csv, metadatos
from seguros.presentacion import graficas

def parametros(c,u):
    return ParametrosSimulacion(u,c["horizonte_anios"],c["tasa_siniestros"],c["gamma_forma"],c["gamma_escala"])

def escenarios(c):
    pura = prima_pura(parametros(c, c["capitales"][0]))
    politicas={"fija":{"tasa_fija":c["tasa_fija"]},"variable":{"coeficiente_a":c["coeficiente_a"],"exponente_b":c["exponente_b"],"prima_pura":pura}}
    return [Escenario(f"{tipo}-{u}",parametros(c,u),tipo,p,c["replicas"],c["semilla_base"]) for tipo,p in politicas.items() for u in c["capitales"]]

def validar_lcg(c, salida, *, configuracion=None, tipo_ejecucion="piloto"):
    from seguros.aleatoriedad.lcg import LCG
    from seguros.aleatoriedad.validacion import validar_lcg as validar
    salida = Path(salida)
    muestra=LCG(c["semilla_base"]).generar(c["muestra_validacion"])
    reportes=[validar(muestra,alfa=a,clases=c["clases_chi"]) for a in (c["alfa"],c["alfa_complementaria"])]
    datos = metadatos(c, configuracion=configuracion, tipo_ejecucion=tipo_ejecucion)
    guardar_json(salida/"validaciones/lcg.json",dict(metadatos=datos,reportes=reportes))
    guardar_csv(salida/"tablas/validacion_lcg.csv", [prueba for reporte in reportes for prueba in reporte])
    graficas.histograma(muestra,salida/"graficas/lcg.png","Uniformidad LCG","U",([0,1],[1,1]))
    return reportes

def validar_distribuciones(c,salida, *, configuracion=None, tipo_ejecucion="piloto"):
    from seguros.aleatoriedad.lcg import LCG
    from seguros.distribuciones.exponencial import DistribucionExponencial
    from seguros.distribuciones.gamma import DistribucionGamma
    from seguros.distribuciones.validacion import validar_distribucion
    salida = Path(salida)
    rng=LCG(c["semilla_base"]); reportes={}
    for nombre,dist,unidad in [("exponencial",DistribucionExponencial(c["tasa_siniestros"],rng),"Años"),("gamma",DistribucionGamma(c["gamma_forma"],c["gamma_escala"],rng),"USD")]:
        reporte=validar_distribucion(dist,c["muestra_validacion"]); reportes[nombre]=reporte
        graficas.histograma(reporte["muestra"],salida/f"graficas/{nombre}.png",nombre,unidad,(reporte["x"],reporte["densidad"]))
    datos = metadatos(c, configuracion=configuracion, tipo_ejecucion=tipo_ejecucion)
    guardar_json(salida/"validaciones/distribuciones.json",dict(metadatos=datos,reportes=reportes))
    guardar_csv(salida/"tablas/validacion_distribuciones.csv", [
        dict(distribucion=nombre,
             **{clave: valor for clave, valor in reporte.items()
                if clave not in ("muestra", "x", "densidad", "eficiencia")},
             **(reporte.get("eficiencia") or {}))
        for nombre, reporte in reportes.items()
    ])
    return reportes

def ejecutar(c, salida, barrer=None, *, configuracion=None, tipo_ejecucion="piloto"):
    """Ejecuta barrido y comparacion usando la malla comun de la configuracion."""
    return _ejecutar_escenarios(c, salida, escenarios(c), barrer,
                               configuracion=configuracion, tipo_ejecucion=tipo_ejecucion)


def ejecutar_monte_carlo(c, salida, politica="fija", capital=None, *,
                        configuracion=None, tipo_ejecucion="piloto"):
    """Delega un solo escenario al barrido real, sin implementar otro estimador."""
    if politica not in ("fija", "variable"):
        raise ValueError("politica debe ser fija o variable")
    capital = c["capitales"][0] if capital is None else capital
    configuracion_escenario = dict(c, capitales=[capital])
    lista = [e for e in escenarios(configuracion_escenario) if e.tipo_politica == politica]
    resultado = _ejecutar_escenarios(
        configuracion_escenario, salida, lista, configuracion=configuracion,
        tipo_ejecucion=tipo_ejecucion,
    )
    return resultado.resultados[0]


def _ejecutar_escenarios(c, salida, lista, barrer=None, *,
                        configuracion=None, tipo_ejecucion="piloto"):
    origen = "motor_real" if barrer is None else "inyectado"
    if barrer is None:
        from seguros.experimentacion.barrido import barrer_capital as barrer
    salida = Path(salida)
    opciones = dict(nivel_confianza=c["nivel_confianza"], umbral_ruina=c["umbral_ruina"])
    if "uniformes_por_replica" in c:
        opciones["uniformes_por_replica"] = c["uniformes_por_replica"]
    inicio = perf_counter()
    resultado = barrer(lista, **opciones)
    if not resultado.resultados:
        raise ValueError("El barrido no produjo resultados; no se exportara una corrida vacia")
    duracion_simulacion = perf_counter() - inicio
    datos = metadatos(c, configuracion=configuracion, tipo_ejecucion=tipo_ejecucion)
    datos.update(segundos_simulacion=duracion_simulacion, origen=origen)
    datos["escenarios"] = lista
    datos["limitaciones"] = [
        "Capital optimo conservador pendiente del contrato de analisis de Cael; no representa un capital inexistente."
    ]
    for r in resultado.resultados:
        if not r.capitales_finales:
            datos["limitaciones"].append(f"Sin muestra de capital final: {r.politica_primas}, u={r.capital_inicial:g}")
        if not r.convergencia:
            datos["limitaciones"].append(f"Sin convergencia: {r.politica_primas}, u={r.capital_inicial:g}")
    guardar_csv(salida/"tablas/barrido.csv", _filas_barrido(resultado))
    guardar_json(salida/"tablas/comparacion.json", dict(metadatos=datos, capitales_optimos=resultado.capitales_optimos, comparacion=resultado.comparacion))
    diferencias = resultado.comparacion.get("diferencias_emparejadas", [])
    if diferencias:
        guardar_csv(salida/"tablas/comparacion.csv", diferencias)
    convergencia = [dict(politica=r.politica_primas, capital_inicial=r.capital_inicial, replicas=n, probabilidad_ruina=p) for r in resultado.resultados for n,p in r.convergencia]
    if convergencia:
        guardar_csv(salida/"tablas/convergencia.csv", convergencia)
    capitales_finales = [
        dict(politica=r.politica_primas, capital_inicial=r.capital_inicial,
             replica=indice, capital_final=capital)
        for r in resultado.resultados for indice, capital in enumerate(r.capitales_finales)
    ]
    if capitales_finales:
        guardar_csv(salida/"tablas/capitales_finales.csv", capitales_finales)
    optimos = resultado.capitales_optimos.get("por_politica", {})
    if optimos:
        guardar_csv(salida/"tablas/capitales_optimos.csv", [
            dict(politica=politica, capital_optimo=capital, criterio="puntual", umbral=c["umbral_ruina"],
                 estado="sin_capital_en_malla" if capital is None else "disponible")
            for politica, capital in optimos.items()
        ])
    graficas.riesgo(resultado.resultados,salida/"graficas/riesgo.png",c["umbral_ruina"], c["nivel_confianza"])
    for i,r in enumerate(resultado.resultados):
        if r.capitales_finales:
            graficas.histograma(r.capitales_finales,salida/f"graficas/capital_{i}.png",f"Capital final U({c['horizonte_anios']:g} años): {r.politica_primas}, u={r.capital_inicial:g}","Capital final (USD)", politica=r.politica_primas)
        if r.convergencia:
            graficas.convergencia(r.convergencia,salida/f"graficas/convergencia_{i}.png", r.politica_primas, r.capital_inicial)
    datos["segundos_simulacion_y_exportacion"] = perf_counter() - inicio
    guardar_json(salida/"tablas/barrido.json",dict(metadatos=datos,resultado=resultado))
    guardar_json(salida/"tablas/metadatos.json", datos)
    return resultado


def _filas_barrido(resultado):
    """Adjunta los IC normales ya calculados por Cael, sin recalcularlos."""
    from seguros.infraestructura.exportadores import normalizar

    por_politica = resultado.comparacion.get("por_politica", {})
    for r in resultado.resultados:
        fila = normalizar(r)
        fila.pop("capitales_finales", None)
        fila.pop("convergencia", None)
        intervalos = por_politica.get(r.politica_primas, {}).get("ic_normal_por_capital", {})
        intervalo = intervalos.get(f"{r.capital_inicial:g}", (None, None))
        fila.update(ic_normal_inferior=intervalo[0], ic_normal_superior=intervalo[1])
        yield fila

def ejemplos(c,salida, *, configuracion=None, tipo_ejecucion="piloto"):
    from seguros.aleatoriedad.lcg import LCG
    from seguros.dominio.politicas import PoliticaPrimaFija,PoliticaPrimaVariable
    from seguros.simulacion.motor import MotorSimulacion
    salida = Path(salida)
    p=parametros(c,c["capitales"][len(c["capitales"])//2]); pura=prima_pura(p)
    politicas=[("fija",PoliticaPrimaFija(c["tasa_fija"])),("variable",PoliticaPrimaVariable(c["coeficiente_a"],c["exponente_b"],pura))]
    series=[(nombre,MotorSimulacion().simular(p,politica,LCG(c["semilla_base"]),registrar_trayectoria=True).trayectoria) for nombre,politica in politicas]
    graficas.trayectorias(series,salida/"graficas/trayectorias.png")
    datos = metadatos(c, configuracion=configuracion, tipo_ejecucion=tipo_ejecucion)
    guardar_json(salida/"tablas/trayectorias.json",dict(metadatos=datos,series=series))
    guardar_csv(salida/"tablas/trayectorias.csv", [dict(politica=nombre, tiempo=punto.tiempo, reserva=punto.reserva, evento=punto.evento, tasa_prima=punto.tasa_prima) for nombre, puntos in series for punto in puntos])
    return series


def _comparar_con_barrido(resultado_calibracion, barrido_path):
    import json

    ruta = Path(barrido_path)
    datos = json.loads(ruta.read_text(encoding="utf-8"))
    resultados_barrido = datos.get("resultado", {}).get("resultados", [])
    if not resultados_barrido:
        raise ValueError(f"El archivo de barrido no contiene resultados: {ruta}")

    horizonte_simulacion = datos.get("metadatos", {}).get("parametros", {}).get("horizonte_anios")
    por_clave = {
        (r["politica_primas"], float(r["capital_inicial"])): r
        for r in resultados_barrido
    }
    filas = []
    for punto in resultado_calibracion.puntos:
        u = float(punto.capital)
        var = por_clave.get(("variable", u))
        fija = por_clave.get(("fija", u))
        filas.append(dict(
            capital=u,
            recargo_teorico_de_vylder=punto.recargo_teorico,
            recargo_aplicado=punto.recargo_aplicado,
            probabilidad_ruina_ultima_de_vylder_aplicada=punto.probabilidad_ruina_ultima_aplicada,
            horizonte_empirico_anios=horizonte_simulacion,
            probabilidad_ruina_empirica_variable=var["probabilidad_ruina"] if var else None,
            ic_wilson_inferior_variable=var["ic_inferior"] if var else None,
            ic_wilson_superior_variable=var["ic_superior"] if var else None,
            probabilidad_ruina_empirica_fija=fija["probabilidad_ruina"] if fija else None,
            ic_wilson_inferior_fija=fija["ic_inferior"] if fija else None,
            ic_wilson_superior_fija=fija["ic_superior"] if fija else None,
        ))
    return filas


def calibrar_de_vylder(
    c,
    salida=None,
    *,
    objetivo_ruina=None,
    capitales_calibracion=None,
    rutas_escritura=(),
    barrido_path=None,
    configuracion=None,
    tipo_ejecucion="piloto",
):
    """Calibra (A, B) mediante De Vylder, actualiza configuraciones indicadas y exporta auditoría."""
    from seguros.dominio.calibracion import calibrar_de_vylder as calibrar_dominio
    from seguros.infraestructura.configuracion import cargar_configuracion, guardar_configuracion

    objetivo = c["umbral_ruina"] if objetivo_ruina is None else float(objetivo_ruina)
    malla = c["capitales"] if capitales_calibracion is None else list(capitales_calibracion)
    resultado = calibrar_dominio(
        tasa_siniestros=c["tasa_siniestros"],
        gamma_forma=c["gamma_forma"],
        gamma_escala=c["gamma_escala"],
        capitales=malla,
        objetivo_ruina_ultima=objetivo,
    )

    rutas_actualizadas = []
    for ruta in rutas_escritura:
        destino = Path(ruta)
        actual = cargar_configuracion(destino)
        actualizado = dict(
            actual,
            coeficiente_a=resultado.coeficiente_a,
            exponente_b=resultado.exponente_b,
        )
        guardar_configuracion(destino, actualizado)
        rutas_actualizadas.append(str(destino.resolve()))

    comparacion_horizontes = (
        _comparar_con_barrido(resultado, barrido_path) if barrido_path is not None else None
    )

    if salida is not None:
        salida = Path(salida)
        config_efectiva = dict(
            c,
            coeficiente_a=resultado.coeficiente_a,
            exponente_b=resultado.exponente_b,
        )
        datos = metadatos(config_efectiva, configuracion=configuracion, tipo_ejecucion=tipo_ejecucion)
        datos["rutas_configuracion_actualizadas"] = rutas_actualizadas
        datos["notas_metodologicas"] = [
            "De Vylder aproxima la probabilidad de ruina ultima (horizonte infinito); no es equivalente a la probabilidad de ruina empirica a 5 anios.",
            "La ley potencial A*u^B es un ajuste aproximado sobre los recargos teoricos rho_i y no garantiza exactamente el objetivo de ruina ultima en cada capital.",
            "No se descartan puntos con recargo teorico superior a 1 durante el ajuste; en la politica variable el recargo aplicado se limita con min(A*U(j-1)^B, 1).",
            f"Durante la simulacion de 5 anios la reserva U(j-1) varia respecto al capital inicial u; el limite de saturacion del 100 % se alcanza en U <= {resultado.capital_saturacion:.2f} USD.",
        ]
        if objetivo_ruina is None:
            datos["notas_metodologicas"].append(
                f"Se adopto umbral_ruina={objetivo:g} como objetivo de ruina ultima por defecto; ambos parametros representan horizontes distintos."
            )
        payload = dict(metadatos=datos, resultado=resultado)
        if comparacion_horizontes is not None:
            payload["comparacion_horizontes"] = comparacion_horizontes
            guardar_csv(salida / "tablas/comparacion_de_vylder_vs_5_anios.csv", comparacion_horizontes)
        guardar_json(salida / "tablas/calibracion_de_vylder.json", payload)
        guardar_csv(salida / "tablas/calibracion_de_vylder.csv", list(resultado.puntos))

    return resultado
