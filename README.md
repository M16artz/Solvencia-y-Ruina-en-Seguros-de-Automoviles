# Simulación Monte Carlo de ruina en seguros

Python 3.11+. Simulador Cramér–Lundberg con primas fijas y variables. Los escenarios son sintéticos y los parámetros A/B de la prima variable se calibran mediante la aproximación de De Vylder (`python main.py calibrar-de-vylder`, ruina última sobre la malla positiva; distinto del horizonte empírico de 5 años).

La CLI en `presentacion` invoca los casos de uso de `aplicacion`, que coordinan los contratos de dominio, aleatoriedad, distribuciones, simulación y experimentación. `infraestructura` carga configuraciones y exporta resultados; `presentacion/graficas.py` dibuja los datos ya calculados. Ninguna fórmula estadística se implementa en consola o gráficas. El análisis disponible de Cael sigue dentro de `experimentacion/barrido.py`.

```sh
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate
python -m pip install -r requirements.txt
python main.py verificar-config
python main.py --help
python -m pytest -q
```

El checkout se ejecuta sin instalación editable. Para importar `seguros` desde otros programas, usar `python -m pip install -e .`. En Windows se puede sustituir `python` por `.venv\Scripts\python.exe` sin activar el entorno.

Flujo de desarrollo completo (los cuatro comandos generan el conjunto de tablas y figuras):

```sh
python main.py validar-lcg --config config/dev.json --salida resultados/piloto
python main.py validar-distribuciones --config config/dev.json --salida resultados/piloto
python main.py trayectorias --config config/dev.json --salida resultados/piloto
python main.py ejecutar --config config/dev.json --salida resultados/piloto
```

La integración real es obligatoria: no se omite cuando falta el barrido. La continuación de Ola 5 pasó 265 pruebas sin fallos ni omisiones. El [informe de entrega](docs/entrega_ola5.md) detalla cambios, pruebas, artefactos, pendientes y propuestas de commits/PR. La revisión anterior permanece como registro histórico.

También puede ejecutarse un solo escenario Monte Carlo reutilizando el motor y el agregador reales:

```sh
python main.py monte-carlo --config config/dev.json --politica variable --capital 50000 --salida resultados/piloto_individual
```

La semilla se deriva según la malla completa de cada ejecución. Un escenario aislado usa el índice de flujo 0; no se debe esperar que coincida numéricamente con su fila en una malla mayor. Dos ejecuciones equivalentes del mismo escenario sí son reproducibles.

`--tipo piloto` es el valor por defecto y guarda en `resultados/piloto`; `--tipo oficial` usa `resultados/oficial`, y `--tipo exploratoria` usa `resultados/exploratoria`. `--salida` permite un destino explícito. El tipo es una etiqueta explícita, no se infiere únicamente de N ni de la carpeta.

| Salida relativa a `--salida` | Contenido |
|---|---|
| `tablas/barrido.csv` | Métricas por escenario, IC Wilson y normal |
| `tablas/barrido.json` | DTO completo, capitales finales, convergencia y metadatos |
| `tablas/metadatos.json` | Fecha UTC, semilla, parámetros, commit, cambios locales, versiones y tiempos |
| `tablas/comparacion.csv`, `comparacion.json` | Diferencias emparejadas y comparación de Cael |
| `tablas/capitales_optimos.csv` | Capitales puntuales; celda vacía cuando son `None` |
| `tablas/capitales_finales.csv` | Capital final por política, capital inicial y réplica (índice desde 0) |
| `tablas/convergencia.csv` | Estimaciones por prefijos de réplicas |
| `tablas/validacion_lcg.csv`, `validacion_distribuciones.csv` | Contrastes, momentos y eficiencia Gamma |
| `tablas/trayectorias.csv`, `trayectorias.json` | Eventos de las dos trayectorias de ejemplo |
| `validaciones/*.json` | Validaciones completas con metadatos |
| `graficas/*.png` | LCG, densidades, trayectorias, riesgo con IC, capital final y convergencia; 300 dpi |

Los CSV científicos resumen las métricas; las muestras y densidades de validación quedan completas en JSON. El exportador genérico serializa estructuras anidadas como JSON dentro de una celda CSV y admite columnas heterogéneas y tipos NumPy. JSON conserva `None` como `null`; en CSV es una celda vacía. El óptimo puntual `None` se etiqueta `sin_capital_en_malla`; el conservador pendiente se registra como limitación, sin inventar un valor nulo.

Los metadatos incluyen commit, indicador de cambios locales, fecha UTC, semilla, N, tipo de corrida, configuración efectiva, ruta de origen, SHA-256 de los parámetros y versiones. `cambios_locales=true` indica que el commit solo no identifica todo el código ejecutado. En Monte Carlo individual, los parámetros y escenarios registran también el capital/política seleccionados.

Para verificar reproducibilidad comparar `resultado` de `barrido.json`; fechas y tiempos cambian. Usar destinos distintos para conservar corridas: se sobrescriben archivos por nombre y no se limpian artefactos antiguos. Los CSV/JSON/PNG están ignorados por Git. Una muestra/convergencia opcional ausente omite esa gráfica y queda registrada como limitación. Una corrida sin resultados y una gráfica sin datos se rechazan explícitamente.

`config/dev.json` y `config/oficial.json` solo difieren en N (1.000 y 50.000). La carga rechaza campos faltantes/nulos, tipos o mallas inválidos y presupuestos superiores al período LCG. La clave opcional `uniformes_por_replica` modifica el bloque de 1.000 usado por Cael. Su agotamiento produce código de salida 2 con escenario y réplica; no descarta réplicas ni reutiliza bloques. El presupuesto es un límite operativo, no una cota matemática del consumo. Cambiarlo cambia los subflujos: repetir toda la corrida y conservar metadatos.

El PR #4 ya estaba fusionado al comenzar. La [revisión técnica](docs/revision_ola4_ola5.md) recomienda cambios de seguimiento a Cael: criterio conservador, validación de parámetros emparejados y mallas, contrato y rendimiento. La aplicación exporta las métricas disponibles sin reemplazar su análisis; el capital conservador no se anuncia como implementado.

Las comparaciones actuales de la aplicación construyen la misma malla y parámetros de siniestros para ambas políticas. La validación general de entradas incompatibles/incompletas sigue pendiente en experimentación; no se corrigió duplicando esa lógica en la aplicación. El error estándar de varianza reportado por la validación de distribuciones usa una aproximación normal; se conserva y se señala esa limitación, sin modificar el módulo de Katheryn.

Después de resolver los pendientes, ejecutar la corrida oficial:

```sh
python main.py verificar-config --config config/oficial.json
python main.py validar-lcg --config config/oficial.json --tipo oficial
python main.py validar-distribuciones --config config/oficial.json --tipo oficial
python main.py trayectorias --config config/oficial.json --tipo oficial
python main.py ejecutar --config config/oficial.json --tipo oficial
```

El piloto actual generó 8 CSV, 6 JSON y 53 PNG en `resultados/piloto`, con 1.000 réplicas por escenario. Simulación: 7,59 s; simulación más exportación medida hasta antes de escribir los JSON finales: 17,06 s. La proyección lineal es de unos 6,3 minutos solo de simulación oficial, más exportación, sin garantía de tiempo. Los resultados coinciden exactamente con el piloto anterior. No se ejecutaron las 50.000 réplicas ni se realizaron commits, push, PR o merges durante esta continuación.
