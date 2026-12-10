"""FastAPI como adaptador de entrada; cálculos en casos de uso síncronos."""
from functools import lru_cache
import logging
from pathlib import Path
from typing import Literal
from fastapi import FastAPI, APIRouter, Depends, Request
from fastapi.exceptions import RequestValidationError, ResponseValidationError
from fastapi.responses import JSONResponse, FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException
from seguros.aplicacion.laboratorio import Laboratorio, NoDisponible, Ocupado
from .documentacion import HTML
from .esquemas import (
    ErrorHTTP, SecuenciaSolicitud, ValidacionSolicitud, DistribucionSolicitud,
    TrayectoriaSolicitud, ActuarialSolicitud, MonteCarloSolicitud, Configuracion,
    Respuesta, Secuencia, Distribucion, Trayectorias, Actuarial, Experimento,
    ResumenExperimento, Salud, Sistema, PuntoConvergencia, ResultadoPrueba,
    HistoriaBarridoSolicitud, HistoriaFuturosSolicitud, HistoriaBarrido, HistoriaFuturos,
)

app = FastAPI(title="ACTUARIA LAB", version="0.1.0", docs_url=None, redoc_url=None, description="Laboratorio local. Resultados didácticos y archivos científicos trazables. Las capacidades pendientes responden 501/503.")
router = APIRouter(prefix="/api/v1", responses={422: {"model": ErrorHTTP}, 501: {"model": ErrorHTTP}, 503: {"model": ErrorHTTP}, 404: {"model": ErrorHTTP}, 500: {"model": ErrorHTTP}})

@lru_cache
def laboratorio():
    return Laboratorio()

Lab = Depends(laboratorio)

def error(estado, mensaje, codigo, detalles=()):
    return JSONResponse(status_code=codigo, content=ErrorHTTP(estado=estado, mensaje=mensaje, detalles=list(detalles)).model_dump())

@app.exception_handler(RequestValidationError)
def parametros_invalidos(request, exc):
    return error("error", "Revisa los parámetros de la solicitud.", 422, [f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in exc.errors()])

@app.exception_handler(ValueError)
def valor_invalido(request, exc):
    return error("error", str(exc), 422)

@app.exception_handler(KeyError)
def no_encontrado(request, exc):
    return error("no_encontrado", "No se encontró el experimento; los resultados didácticos se conservan solo durante esta sesión (máximo 12).", 404)

@app.exception_handler(NoDisponible)
def no_disponible(request, exc):
    return error("pendiente" if "Gamma" in str(exc) else "no_disponible", str(exc), 501 if "Gamma" in str(exc) else 503)

@app.exception_handler(Ocupado)
def ocupado(request, exc):
    return error("ocupado", str(exc), 503)

@app.exception_handler(HTTPException)
def http_error(request, exc):
    return error("no_encontrado" if exc.status_code == 404 else "error", "Recurso no encontrado." if exc.status_code == 404 else "La solicitud no está permitida.", exc.status_code)

@app.exception_handler(ResponseValidationError)
@app.exception_handler(Exception)
def ejecucion_fallida(request, exc):
    logging.getLogger(__name__).error("Error de ejecución", exc_info=exc)
    return error("error", "La ejecución no pudo completarse. Consulta el registro del backend; no se publican resultados parciales.", 500)

@router.get("/health", response_model=Salud, tags=["Sistema"])
def health():
    return {"estado": "ok", "version": "0.1.0"}

@router.get("/system", response_model=Sistema, tags=["Sistema"])
def system(lab: Laboratorio = Lab):
    meta = lab.envolver(None)
    try:
        lab.oficial()
        estado_oficial = "disponible"
    except NoDisponible:
        estado_oficial = "no_disponible"
    return dict(nombre="ACTUARIA LAB — Solvency & Risk Simulation System", version="0.1.0", commit=meta["commit"], cambios_locales=meta["cambios_locales"], capacidades=[
        dict(nombre=n, estado=e, detalle=d) for n,e,d in [
            ("LCG", "disponible", "Park–Miller 48271; chi², KS y corridas"),
            ("Distribuciones", "disponible", "Exponencial inversa y Gamma por rechazo"),
            ("Traza Gamma", "pendiente", "Observador científico requiere autorización"),
            ("Trayectorias", "disponible", "Ruina estricta, continuación hasta T y comparación CRN"),
            ("Monte Carlo", "disponible", "Experimentos acotados, Wilson y convergencia real"),
            ("Capital conservador", "pendiente", "Contrato de análisis de Cael pendiente"),
            ("Resultados oficiales", estado_oficial, "Solo archivos con procedencia oficial; pilotos separados"),
        ]])

@router.get("/config/dev", response_model=Configuracion, tags=["Sistema"])
def config_dev(lab: Laboratorio = Lab):
    return lab.configuracion()

@router.get("/config/official", response_model=Configuracion, tags=["Sistema"])
def config_oficial(lab: Laboratorio = Lab):
    return lab.configuracion("official")

@router.post("/random/sequence", response_model=Respuesta[Secuencia], tags=["Aleatoriedad"])
def sequence(body: SecuenciaSolicitud, lab: Laboratorio = Lab):
    return lab.secuencia(**body.model_dump())

@router.post("/random/validate", response_model=Respuesta[list[ResultadoPrueba]], tags=["Validación"])
def validate(body: ValidacionSolicitud, lab: Laboratorio = Lab):
    return lab.validar(**body.model_dump())

@router.get("/validation", response_model=Respuesta[list[ResultadoPrueba]], tags=["Validación"])
def validation(modo: Literal["dev", "official"] = "dev", lab: Laboratorio = Lab):
    return lab.validaciones_guardadas(oficial=modo == "official")

@router.post("/distributions/exponential", response_model=Respuesta[Distribucion], tags=["Distribuciones"])
@router.post("/distributions/exponential/trace", response_model=Respuesta[Distribucion], tags=["Distribuciones"])
def exponential(body: DistribucionSolicitud, lab: Laboratorio = Lab):
    return lab.distribucion("exponential", **body.model_dump())

@router.post("/distributions/gamma", response_model=Respuesta[Distribucion], tags=["Distribuciones"])
def gamma(body: DistribucionSolicitud, lab: Laboratorio = Lab):
    return lab.distribucion("gamma", **body.model_dump())

@router.post("/distributions/gamma/trace", response_model=Respuesta[Distribucion], tags=["Distribuciones"], description="501 mientras no exista instrumentación autorizada del contrato Gamma.")
def gamma_trace(body: DistribucionSolicitud, lab: Laboratorio = Lab):
    return lab.distribucion("gamma", **body.model_dump(), traza=True)

@router.post("/actuarial/evaluate", response_model=Respuesta[Actuarial], tags=["Actuarial"])
@router.post("/actuarial/policies", response_model=Respuesta[Actuarial], tags=["Actuarial"])
def actuarial(body: ActuarialSolicitud, lab: Laboratorio = Lab):
    return lab.actuarial(body.capital)

@router.post("/simulation/trajectory", response_model=Respuesta[Trayectorias], tags=["Simulación"])
def trajectory(body: TrayectoriaSolicitud, lab: Laboratorio = Lab):
    return lab.trayectoria(body.semilla, body.capital, comparar=False, politica=body.politica)

@router.post("/simulation/compare", response_model=Respuesta[Trayectorias], tags=["Simulación"])
def compare(body: TrayectoriaSolicitud, lab: Laboratorio = Lab):
    return lab.trayectoria(body.semilla, body.capital)

@router.post("/monte-carlo/run", response_model=Respuesta[Experimento], tags=["Experimentos"])
def run(body: MonteCarloSolicitud, lab: Laboratorio = Lab):
    return lab.monte_carlo(**body.model_dump())

@router.post("/historia/barrido", response_model=Respuesta[HistoriaBarrido], tags=["Historia"], description="Malla fija 0..110.000 USD (paso 10.000), 500 réplicas por política, mismos flujos que barrer_capital. En memoria por semilla (últimas 4).")
def historia_barrido(body: HistoriaBarridoSolicitud, lab: Laboratorio = Lab):
    return lab.historia_barrido(body.semilla)

@router.post("/historia/futuros", response_model=Respuesta[HistoriaFuturos], tags=["Historia"], description="Eventos de réplicas concretas; la réplica k coincide con la réplica k de /historia/barrido. Fuera de malla usa el flujo del capital de malla inferior.")
def historia_futuros(body: HistoriaFuturosSolicitud, lab: Laboratorio = Lab):
    return lab.historia_futuros(**body.model_dump())

@router.get("/experiments", response_model=list[ResumenExperimento], tags=["Experimentos"])
def experiments(lab: Laboratorio = Lab):
    return lab.listar()

@router.get("/experiments/{identificador}", response_model=Respuesta[Experimento], tags=["Experimentos"])
def experiment(identificador: str, lab: Laboratorio = Lab):
    return lab.experimento(identificador)

@router.get("/experiments/{identificador}/convergence", response_model=Respuesta[list[PuntoConvergencia]], tags=["Experimentos"])
def convergence(identificador: str, lab: Laboratorio = Lab):
    datos = dict(lab.experimento(identificador))
    datos["resultados"] = [dict(politica=r["politica_primas"], capital=r["capital_inicial"], puntos=r["convergencia"]) for r in datos["resultados"]["barrido"]["resultados"]]
    return datos

@router.get("/results/official", response_model=Respuesta[Experimento], tags=["Resultados"])
def official(lab: Laboratorio = Lab):
    return lab.oficial()

app.include_router(router)

@app.get("/docs", response_class=HTMLResponse, include_in_schema=False)
def documentacion():
    return HTML

# Distribución offline opcional: una compilación de Vite, sin otro servidor.
DIST = Path(__file__).resolve().parents[4] / "frontend" / "dist"
if DIST.is_dir():
    app.mount("/assets", StaticFiles(directory=DIST / "assets"), name="assets")

    @app.get("/{ruta:path}", include_in_schema=False)
    def frontend(ruta: str):
        if ruta == "api" or ruta.startswith("api/"):
            raise HTTPException(404)
        return FileResponse(DIST / "index.html")
