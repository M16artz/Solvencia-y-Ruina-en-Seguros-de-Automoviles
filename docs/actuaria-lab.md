# ACTUARIA LAB — Solvency & Risk Simulation System

Laboratorio local React/TypeScript conectado al motor Python existente. Ocho módulos navegables; resultados didácticos separados de archivos piloto y oficiales. No se cambian algoritmos ni DTO compartidos del equipo. No se modifican los cambios previos de Ola 5 para implementar la web.

## Historia guiada y laboratorio

La aplicación abre en la **historia guiada**, pensada para la exposición: cuatro pasos sin teoría en pantalla.

| Ruta | Paso | Datos del motor |
|---|---|---|
| `/` | Un futuro posible | `POST /api/v1/historia/futuros` (eventos de un futuro) |
| `/500-futuros` | 500 futuros | `POST /api/v1/historia/barrido` |
| `/cuanto-capital` | ¿Cuánto capital? | `POST /api/v1/historia/barrido` y `/historia/futuros` |
| `/fija-o-variable` | ¿Fija o variable? | `POST /api/v1/historia/barrido` y `/historia/futuros` |

El escenario (prima y dinero inicial, de $0 a $110.000) viaja en la URL (`?prima=fija&capital=20000`) y se aplica con **Guardar cambios**. La historia usa la semilla 12345, una malla de 12 capitales (0 a 110.000 cada 10.000) y 500 futuros por capital; un capital tipeado fuera de la malla usa los futuros del capital de malla inmediatamente inferior. La web no simula ni estima: solo cuenta y ordena valores que devuelve la API.

Los ocho módulos técnicos del laboratorio viven bajo `/laboratorio` (por ejemplo `/laboratorio/monte-carlo`); las rutas anteriores (`/monte-carlo`, etc.) redirigen allí.

## Instalación

Entorno verificado: Windows, Python 3.14.4, Node.js 24.15.0 y npm 11.12.1. El motor declara Python >=3.11; la instantánea `requirements-api.lock` reproduce el entorno Python 3.14 probado, no una matriz multiplataforma. Para otros Python compatibles, resolver `requirements.txt` y los extras del proyecto y ejecutar las pruebas; no se afirma haber probado esa matriz. El frontend declara Node 22.12 o superior de la rama 22, o Node >=24; se recomienda el Node 24 utilizado.

Desde la raíz, Windows:

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements-api.lock
.venv\Scripts\python.exe -m pip install -e .
cd frontend
npm.cmd ci
```

Linux:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-api.lock
.venv/bin/python -m pip install -e .
cd frontend
npm ci
```

La instalación inicial requiere red. No se utiliza CDN en ejecución, ni base de datos, autenticación, Redis, Docker o servicios externos. Las fuentes Barlow, Barlow Condensed y JetBrains Mono se empaquetan localmente desde Fontsource; KaTeX incluye sus fuentes. Las licencias están en `docs/licencias/` y en los paquetes originales.

## Desarrollo

Dos terminales desde la raíz:

```powershell
.venv\Scripts\python.exe -m uvicorn seguros.presentacion.api.app:app --app-dir src --reload --host 127.0.0.1 --port 8000
```

```powershell
cd frontend
npm.cmd run dev
```

Abrir `http://127.0.0.1:5173`. Vite redirige `/api` al puerto 8000; no hay CORS abierto. Los servidores escuchan únicamente en loopback. La consola se conserva: `.venv\Scripts\python.exe main.py --help`.

Arranque conjunto, desde cualquier directorio:

```powershell
scripts\iniciar-lab.cmd
```

```sh
sh scripts/iniciar-lab.sh
```

Ctrl+C detiene los procesos propios. No se abren ventanas de consola adicionales. Si los puertos ya están ocupados, detener primero el servidor que corresponda; no se terminan procesos ajenos automáticamente.

## Presentación sin Internet

```powershell
cd frontend
npm.cmd run build
cd ..
scripts\iniciar-lab.cmd --presentacion
```

Linux: `sh scripts/iniciar-lab.sh --presentacion` después de compilar. Abrir `http://127.0.0.1:8000` y activar **Presentación**. La API sirve `frontend/dist` y sus recursos. Se puede abrir directamente cada ruta de módulo. Reiniciar el backend si se compiló después de arrancarlo.

El botón pide pantalla completa al navegador. Si no está permitida, conserva la composición de presentación e informa de ello. Fuera de controles, ←/→ cambia de módulo; Escape sale de pantalla completa. La reproducción mantiene botones de pausa y paso. Preferencias del sistema de movimiento reducido desactivan reproducción automática; el paso manual sigue disponible. También se pueden desactivar animaciones en Configuración.

Secuencia sugerida: mapa del modelo → LCG → transformada inversa y Gamma → ecuación de reserva → eventos de trayectoria → Monte Carlo → riesgo → validación. No se lanza Monte Carlo al abrir una página.

## Arquitectura y contratos

```text
frontend (React, TS strict, Router, Motion, Plotly, KaTeX)
  → presentación/api (FastAPI, Pydantic)
    → aplicación/laboratorio.py (casos de uso interactivos)
      → LCG, distribuciones, dominio, motor, barrido existentes
```

`aplicacion/laboratorio.py` reutiliza `parametros` y `escenarios` de los casos de uso existentes. El flujo científico no importa HTTP ni React. La web no implementa LCG, muestreadores, simulación, estimadores, intervalos ni capitales óptimos.

La API síncrona se ejecuta en el pool de hilos de FastAPI; no corre el barrido dentro del event loop asíncrono. Una exclusión mutua permite un solo barrido interactivo simultáneo. Los experimentos se retienen en memoria (12 últimos, se pierden al reiniciar); no son trabajos duraderos ni tienen progreso ficticio. No se almacenan trayectorias completas de Monte Carlo.

TanStack Query posee consultas, resultados y caché. Zustand contiene modo, parámetros de interfaz, identificador seleccionado y reproducción (índice, velocidad, pausa). No se persisten resultados científicos en localStorage. La reproducción no llama al backend por fotograma.

`Serie.eventos` es un contrato HTTP adicional: contabilidad derivada de los puntos y tasas reales, sin modificar `PuntoTrayectoria` o `ResultadoReplica`. Para el dibujo se añade el punto anterior al salto con la reserva previa al siniestro. Los saltos son verticales; el crecimiento entre eventos es lineal. La primera ruina permanece registrada aunque la reserva final sea positiva.

Cada respuesta científica declara identificador, clasificación, configuración, semilla, horizonte, réplicas cuando corresponden, unidades, procedencia, fecha, commit y cambios locales, resultados y advertencias. Los archivos conservan fecha/commit originales; no se atribuyen al árbol actual. Un commit con cambios locales no basta por sí solo para reproducir el árbol.

Documentación completamente local: `http://127.0.0.1:8000/docs`; contrato vivo: `/openapi.json`; copia versionada: `docs/api/openapi.json`. La referencia local sustituye Swagger servido por CDN.

Regeneración de tipos después de modificar **contratos HTTP**:

```powershell
.venv\Scripts\python.exe scripts/exportar_openapi.py
cd frontend
npm.cmd run types:api
```

`frontend/src/api/schema.d.ts` es generado por openapi-typescript y no se edita manualmente. Los modelos HTTP tipan además capitales y diferencias emparejadas de los diccionarios compartidos, sin cambiar los DTO científicos.

## Capacidades y límites

| Módulo | Funcionamiento |
|---|---|
| Sistema | Configuración real, capacidades y mapa navegable |
| LCG | Secuencia y siguiente valor desde Python, estados, periodo, histograma y pares |
| Exponencial | Muestras, momentos, densidad y uniformes observados por el protocolo del generador; inversa de supervivencia |
| Gamma | Muestras reales, momentos, f/g/Mg, constante M y contadores de propuestas/aceptaciones |
| Actuarial | Tasas del dominio, comparación de políticas, ecuación general y balance de trayectoria |
| Simulación | Dos políticas con siniestros comunes, reproducción reversible, métricas y eventos |
| Monte Carlo | Ejecución acotada de ambas políticas, Wilson, convergencia y capital final |
| Riesgo | Puntos evaluados, IC Wilson 95 %, umbral, óptimo puntual y diferencias emparejadas |
| Validación | Chi², KS, corridas, hipótesis, decisiones y consulta de reportes guardados |

LCG: máximo 2.000 valores por petición; salto hasta 100.000. Distribuciones: 2–2.000 muestras; λ entre 0,01 y 100, k entre 1 y 20, θ entre 0,01 y 100.000. Validaciones: 100–10.000 uniformes, 20 clases. Trayectorias usan T y parámetros científicos de desarrollo y permiten capital 0–1.000.000 USD. Monte Carlo: 2–500 réplicas por escenario, hasta 12 capitales únicos ordenados, máximo 3.000 bloques (6.000 réplicas contando las dos políticas). Las cotas son límites operativos de la interfaz; no cambian los JSON científicos.

Historia guiada (`/api/v1/historia/...`): datos del motor para las pantallas de la historia, sin simular en el navegador.

- `POST /historia/barrido {semilla}`: malla fija 0–110.000 USD (paso 10.000, 12 capitales), 500 réplicas por política, T y parámetros de `config/dev.json`. Por capital y política devuelve ψ, IC Wilson, ruinas y, por réplica, `ruina`, `tiempo_ruina`, `capital_final` y `prima_media_anual`; además el óptimo puntual por política (criterio vigente ψ ≤ umbral). Usa los mismos subflujos que `barrer_capital` (`crear_subflujo(semilla, índice de capital, réplica, PresupuestoSemillas(12, 500, 1.000))`), por lo que ψ, ruinas y óptimo coinciden con el barrido (prueba en `tests/integracion/test_historia_api.py`). Comparte el semáforo de experimentos (`503 ocupado`) y se conserva en memoria por semilla (últimas 4).
- `POST /historia/futuros {semilla, capital, politicas, replicas}`: eventos completos (siniestros, cambios de año, montos, reservas, tasa aplicada), `tiempo_ruina`, `capital_final` y tasa de prima de cada año para réplicas concretas. Capital 0–110.000 USD; 1–2 políticas sin repetir; 1–100 réplicas únicas entre 0 y 499. La réplica k coincide con la réplica k de `/historia/barrido`; un capital fuera de malla usa el flujo del capital de malla inferior con su propia reserva inicial y lo informa en `capital_malla`/`indice_malla`.

El barrido mantiene el presupuesto de 1.000 uniformes por réplica del motor; su agotamiento es un error, nunca una réplica sin ruina. Las distribuciones y trayectorias interactivas tienen un límite externo de 100.000 lecturas y fallan explícitamente si se agota; no devuelven muestras parciales.

Estados: `disponible` con cero es un resultado; `null` en el tiempo condicionado significa ninguna ruina observada; `null` en el óptimo significa sin capital que cumpla en la malla. `501 pendiente` identifica la instrumentación Gamma ausente; `503 no_disponible` identifica resultados oficiales ausentes; `503 ocupado` identifica ejecución simultánea; `404 no_encontrado` identifica experimentos perdidos/no existentes; `422 error` parámetros inválidos; `500 error` ejecución fallida. No se serializan NaN/Infinity.

## Dependencias científicas pendientes

- **Gamma individual:** el motor solo expone contadores. El observador opcional se consultó al usuario y no está autorizado todavía. `/distributions/gamma/trace` devuelve 501. No se reconstruyen candidatos ni decisiones fuera del algoritmo.
- **Cael:** capital conservador, comparación de capital requerido, precondiciones del barrido y frontera `<` frente a `<=`. El adaptador construye siempre una malla completa con parámetros comunes. El criterio puntual existente es `<=`; se rotula así.
- **Katheryn:** revisión del error estándar de la varianza y protocolo de densidad. La API omite la aproximación normal cuestionada; conserva los momentos válidos y el motor original.
- **Emilio/equipo:** ratificación A/B y alcance sintético. No se presenta una calibración De Vylder inexistente.
- **Equipo:** acuerdo de presupuesto Juan/Cael y generación/validación de corridas oficiales. No se ejecutaron 50.000 réplicas ni se sobrescribieron archivos oficiales.
- Los prefijos de convergencia no contienen IC; no se inventan bandas ni una evolución de incertidumbre inexistente. Las trayectorias individuales son demostraciones con semilla, no una selección estadísticamente representativa del barrido.

Los pilotos se descubren en `resultados/*/tablas/barrido.json`; los reportes LCG en `resultados/*/validaciones/lcg.json`. Estos archivos están ignorados por la política existente de Git: un clon limpio puede no tener ninguno. La UI muestra vacío y permite generar un experimento didáctico. Para oficiales se exige etiqueta `tipo_ejecucion=oficial` y configuración exactamente igual a `config/oficial.json`; una etiqueta o tamaño grande por sí solos no valida científicamente un resultado. El módulo oficial seguirá indisponible mientras no exista la entrega final validada.

## Pruebas

```powershell
.venv\Scripts\python.exe -m pytest -q
cd frontend
npm.cmd test
npm.cmd run lint
npm.cmd run build
npm.cmd exec playwright -- install chromium
npm.cmd run test:e2e
```

Playwright arranca API y Vite en los puertos locales indicados, o reutiliza servidores ya abiertos fuera de CI. En Windows restringido puede necesitar permiso para acceder a Chromium y finalizar sus propios procesos. La primera descarga de Chromium necesita Internet. Las pruebas posteriores y la aplicación no lo necesitan.

Resultados observados, incidencias y capturas se registran en `docs/verificacion-actuaria-lab.md`. No se declara conformidad WCAG global: existen etiquetas, foco, controles nativos, MathML, alternativas tabulares, escalas compartidas y políticas diferenciadas con trazo/marcador, pero la revisión automática no sustituye pruebas con lectores de pantalla reales.

## Archivos y entrega Git

Código nuevo: `src/seguros/aplicacion/laboratorio.py`, `src/seguros/presentacion/api/`, `frontend/`, `scripts/`, `tests/integracion/test_api.py`. Contratos y documentación: `docs/api/`, esta guía, registro de verificación, licencias y capturas. Cambios en archivos existentes de esta implementación: `.gitignore` y extras de `pyproject.toml`. Se preservaron README, configuración oficial, CLI, casos de uso y pruebas previamente modificados por el usuario.

Unidades propuestas de Conventional Commits: `feat(api): expose scientific laboratory use cases`, `feat(web): add industrial scientific laboratories`, `test(lab): verify local scientific workflows`, `docs(lab): document offline presentation and limitations`. No se solicita ni realiza push a develop/main, merge remoto o creación de PR. Propuesta de PR: **feat: ACTUARIA LAB local scientific interface**, hacia develop después de revisar los cambios, con la evidencia de pruebas y dependencias científicas pendientes descritas aquí.

## Documentación oficial consultada

Configuración contrastada con [React](https://react.dev/learn), [TypeScript strict](https://www.typescriptlang.org/tsconfig/strict.html), [Vite](https://vite.dev/guide/), [Tailwind/Vite](https://tailwindcss.com/docs/installation/using-vite), [Motion](https://motion.dev/docs/react), [Plotly](https://plotly.com/javascript/react/), [KaTeX](https://katex.org/docs/api), [Lucide](https://lucide.dev/guide/react), [Zustand](https://github.com/pmndrs/zustand), [TanStack Query](https://tanstack.com/query/latest/docs/framework/react/overview), [React Router](https://reactrouter.com/start/declarative/installation), [Vitest](https://vitest.dev/guide/), [Testing Library](https://testing-library.com/docs/react-testing-library/intro/), [Playwright](https://playwright.dev/docs/intro), [ESLint](https://eslint.org/docs/latest/use/configure/configuration-files), [Prettier](https://prettier.io/docs/configuration), [FastAPI](https://fastapi.tiangolo.com/tutorial/), [Pydantic](https://docs.pydantic.dev/latest/concepts/models/), [Uvicorn](https://uvicorn.dev/settings/), [Pytest](https://docs.pytest.org/en/stable/how-to/usage.html) y [HTTPX](https://www.python-httpx.org/async/). Para Plotly 4 se comprobaron también los tipos nativos distribuidos por el propio paquete. Las versiones exactas instaladas están en los dos lockfiles.
