from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

def guardar(fig,ruta):
    ruta=Path(ruta); ruta.parent.mkdir(parents=True,exist_ok=True)
    fig.tight_layout(); fig.savefig(ruta,dpi=300); plt.close(fig)

def histograma(muestra,ruta,titulo,xlabel,curva=None):
    fig,ax=plt.subplots(); ax.hist(muestra,bins=40,density=True,alpha=.65,label="Muestra")
    if curva is not None: ax.plot(*curva,label="Densidad teorica"); ax.legend()
    ax.set(title=titulo,xlabel=xlabel,ylabel="Densidad"); guardar(fig,ruta)

def trayectorias(series,ruta):
    fig,ax=plt.subplots()
    for nombre,puntos in series:
        ax.plot([p.tiempo for p in puntos],[p.reserva for p in puntos],label=nombre)
    ax.axhline(0,linestyle="--"); ax.set(xlabel="Tiempo (años)",ylabel="Reserva (USD)",title="Trayectorias de reserva"); ax.legend(); guardar(fig,ruta)

def riesgo(resultados,ruta,umbral):
    fig,ax=plt.subplots()
    for politica in sorted({r.politica_primas for r in resultados}):
        rs=sorted((r for r in resultados if r.politica_primas==politica),key=lambda r:r.capital_inicial)
        x=[r.capital_inicial for r in rs]; ax.plot(x,[r.probabilidad_ruina for r in rs],marker="o",label=politica)
        ax.fill_between(x,[r.ic_inferior for r in rs],[r.ic_superior for r in rs],alpha=.15)
    ax.axhline(umbral,linestyle="--",label="Umbral"); ax.set(xlabel="Capital inicial (USD)",ylabel="Probabilidad de ruina",title="Riesgo por capital inicial"); ax.legend(); guardar(fig,ruta)

def convergencia(puntos,ruta):
    fig,ax=plt.subplots(); ax.plot([p[0] for p in puntos],[p[1] for p in puntos]); ax.set(xlabel="Replicas",ylabel="Probabilidad estimada",title="Convergencia Monte Carlo"); guardar(fig,ruta)
