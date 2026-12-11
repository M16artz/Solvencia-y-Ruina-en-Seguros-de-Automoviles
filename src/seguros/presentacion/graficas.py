from pathlib import Path
import math
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

COLORES_POLITICAS = {"fija": "#0072B2", "variable": "#D55E00"}
ESTILO = {"axes.grid": True, "grid.alpha": .2, "font.size": 10,
          "axes.spines.top": False, "axes.spines.right": False,
          "figure.figsize": (8, 5)}


def _crear_figura():
    with plt.rc_context(ESTILO):
        return plt.subplots()


def _exigir_datos(datos, nombre):
    if not datos:
        raise ValueError(f"No hay datos para la grafica de {nombre}")

def guardar(fig,ruta):
    try:
        ruta=Path(ruta)
        ruta.parent.mkdir(parents=True,exist_ok=True)
        fig.tight_layout()
        fig.savefig(ruta,dpi=300)
    finally:
        plt.close(fig)

def histograma(muestra,ruta,titulo,xlabel,curva=None,politica=None):
    muestra = list(muestra)
    _exigir_datos(muestra, titulo)
    if any(not math.isfinite(valor) for valor in muestra):
        raise ValueError("El histograma requiere valores finitos")
    if curva is not None and (len(curva) != 2 or not len(curva[0]) or len(curva[0]) != len(curva[1])):
        raise ValueError("La densidad requiere coordenadas x/y de igual longitud")
    fig,ax = _crear_figura()
    ax.hist(muestra,bins=40,density=True,alpha=.65,
            color=COLORES_POLITICAS.get(politica, "#0072B2"),
            label=f"Muestra: {politica}" if politica else "Muestra")
    if curva is not None:
        ax.plot(*curva,color="#333333",label="Densidad teorica")
    ax.legend()
    ax.set(title=titulo,xlabel=xlabel,ylabel="Densidad")
    guardar(fig,ruta)

def trayectorias(series,ruta):
    series = list(series)
    _exigir_datos(series, "trayectorias")
    if any(not puntos for _, puntos in series):
        raise ValueError("Cada trayectoria debe contener puntos")
    fig,ax = _crear_figura()
    for nombre,puntos in series:
        tiempos, reservas = coordenadas_trayectoria(puntos)
        ax.plot(tiempos, reservas, label=nombre, color=COLORES_POLITICAS.get(nombre))
    ax.axhline(0,color="#333333",linestyle="--",label="Umbral de ruina U = 0 USD")
    ax.set(xlabel="Tiempo (años)",ylabel="Reserva U(t) (USD)",title="Trayectorias de reserva")
    ax.legend()
    guardar(fig,ruta)

def coordenadas_trayectoria(puntos):
    """Dibuja cada salto en el instante del siniestro usando la tasa registrada."""
    tiempos, reservas = [], []
    anterior = None
    for punto in puntos:
        if anterior is not None and punto.evento == "siniestro":
            tiempos.append(punto.tiempo)
            reservas.append(anterior.reserva + anterior.tasa_prima * (punto.tiempo - anterior.tiempo))
        tiempos.append(punto.tiempo)
        reservas.append(punto.reserva)
        anterior = punto
    return tiempos, reservas


def riesgo(resultados,ruta,umbral,nivel_confianza=.95):
    resultados = list(resultados)
    _exigir_datos(resultados, "riesgo")
    for r in resultados:
        if r.probabilidad_ruina is None or r.ic_inferior is None or r.ic_superior is None:
            raise ValueError("Riesgo requiere probabilidades e intervalos completos")
    fig,ax = _crear_figura()
    for politica in sorted({r.politica_primas for r in resultados}):
        rs=sorted((r for r in resultados if r.politica_primas==politica),key=lambda r:r.capital_inicial)
        color = COLORES_POLITICAS.get(politica)
        x=[r.capital_inicial for r in rs]
        ax.plot(x,[r.probabilidad_ruina for r in rs],marker="o",label=politica,color=color)
        ax.fill_between(x,[r.ic_inferior for r in rs],[r.ic_superior for r in rs],alpha=.15,color=color,label=f"IC Wilson {nivel_confianza:.0%}: {politica}")
    ax.axhline(umbral,color="#333333",linestyle="--",label=f"Umbral {umbral:.1%}")
    ax.set(xlabel="Capital inicial (USD)",ylabel="Probabilidad de ruina",title="Riesgo por capital inicial",ylim=(0,1))
    ax.legend()
    guardar(fig,ruta)

def convergencia(puntos,ruta,politica=None,capital=None):
    puntos = list(puntos)
    _exigir_datos(puntos, "convergencia")
    if any(len(punto) != 2 for punto in puntos):
        raise ValueError("Convergencia requiere pares (replicas, probabilidad)")
    fig,ax = _crear_figura()
    ax.plot([p[0] for p in puntos],[p[1] for p in puntos],
            color=COLORES_POLITICAS.get(politica, "#0072B2"), label=politica or "Estimador")
    titulo = "Convergencia Monte Carlo"
    if capital is not None:
        titulo += f": u={capital:g} USD"
    ax.set(xlabel="Replicas acumuladas",ylabel="Probabilidad estimada",title=titulo,ylim=(0,1))
    ax.legend()
    guardar(fig,ruta)
