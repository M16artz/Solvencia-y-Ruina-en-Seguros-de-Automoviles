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
