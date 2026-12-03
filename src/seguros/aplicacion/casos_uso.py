from pathlib import Path
from seguros.dominio.modelos import ParametrosSimulacion
from seguros.experimentacion.escenario import Escenario
from seguros.infraestructura.exportadores import guardar_json, guardar_csv, metadatos
from seguros.presentacion import graficas

def parametros(c,u):
    return ParametrosSimulacion(u,c["horizonte_anios"],c["tasa_siniestros"],c["gamma_forma"],c["gamma_escala"])

def escenarios(c):
    prima_pura=c["tasa_siniestros"]*c["gamma_forma"]*c["gamma_escala"]
    politicas={"fija":{"tasa_fija":c["tasa_fija"]},"variable":{"coeficiente_a":c["coeficiente_a"],"exponente_b":c["exponente_b"],"prima_pura":prima_pura}}
    return [Escenario(f"{tipo}-{u}",parametros(c,u),tipo,p,c["replicas"],c["semilla_base"]) for tipo,p in politicas.items() for u in c["capitales"]]

def validar_lcg(c, salida):
    from seguros.aleatoriedad.lcg import LCG
    from seguros.aleatoriedad.validacion import validar_lcg as validar
    muestra=LCG(c["semilla_base"]).generar(c["muestra_validacion"])
    reportes=[validar(muestra,alfa=a,clases=c["clases_chi"]) for a in (c["alfa"],c["alfa_complementaria"])]
    guardar_json(salida/"validaciones/lcg.json",dict(metadatos=metadatos(c),reportes=reportes))
    graficas.histograma(muestra,salida/"graficas/lcg.png","Uniformidad LCG","U",([0,1],[1,1]))
    return reportes

def validar_distribuciones(c,salida):
    from seguros.aleatoriedad.lcg import LCG
    from seguros.distribuciones.exponencial import DistribucionExponencial
    from seguros.distribuciones.gamma import DistribucionGamma
    from seguros.distribuciones.validacion import validar_distribucion
    rng=LCG(c["semilla_base"]); reportes={}
    for nombre,dist,unidad in [("exponencial",DistribucionExponencial(c["tasa_siniestros"],rng),"Años"),("gamma",DistribucionGamma(c["gamma_forma"],c["gamma_escala"],rng),"USD")]:
        reporte=validar_distribucion(dist,c["muestra_validacion"]); reportes[nombre]=reporte
        graficas.histograma(reporte["muestra"],salida/f"graficas/{nombre}.png",nombre,unidad,(reporte["x"],reporte["densidad"]))
    guardar_json(salida/"validaciones/distribuciones.json",dict(metadatos=metadatos(c),reportes=reportes))
    return reportes

def ejecutar(c,salida,barrer=None):
    if barrer is None:
        from seguros.experimentacion.barrido import barrer_capital as barrer
    salida=Path(salida); resultado=barrer(escenarios(c),nivel_confianza=c["nivel_confianza"],umbral_ruina=c["umbral_ruina"])
    guardar_json(salida/"tablas/barrido.json",dict(metadatos=metadatos(c),resultado=resultado))
    guardar_csv(salida/"tablas/barrido.csv",resultado.resultados)
    graficas.riesgo(resultado.resultados,salida/"graficas/riesgo.png",c["umbral_ruina"])
    for i,r in enumerate(resultado.resultados):
        if r.capitales_finales: graficas.histograma(r.capitales_finales,salida/f"graficas/capital_{i}.png",f"Capital final: {r.politica_primas}, u={r.capital_inicial}","USD")
        if r.convergencia: graficas.convergencia(r.convergencia,salida/f"graficas/convergencia_{i}.png")
    return resultado

def ejemplos(c,salida):
    from seguros.aleatoriedad.lcg import LCG
    from seguros.dominio.politicas import PoliticaPrimaFija,PoliticaPrimaVariable
    from seguros.simulacion.motor import MotorSimulacion
    p=parametros(c,c["capitales"][len(c["capitales"])//2]); pura=p.tasa_siniestros*p.gamma_forma*p.gamma_escala
    politicas=[("fija",PoliticaPrimaFija(c["tasa_fija"])),("variable",PoliticaPrimaVariable(c["coeficiente_a"],c["exponente_b"],pura))]
    series=[(nombre,MotorSimulacion().simular(p,politica,LCG(c["semilla_base"]),registrar_trayectoria=True).trayectoria) for nombre,politica in politicas]
    graficas.trayectorias(series,salida/"graficas/trayectorias.png")
    guardar_json(salida/"tablas/trayectorias.json",dict(metadatos=metadatos(c),series=series))
