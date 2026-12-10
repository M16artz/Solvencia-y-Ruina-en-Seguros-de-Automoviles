# Revisión técnica de Ola 4 e implementación de Ola 5

Fecha local: 2026-12-02, America/Bogota. Revisión para Miguel Armas.
Base inspeccionada: `152bb6356352e01469fb7cada22d49592fc8e621`.

## Dictamen

**Solicitar cambios de seguimiento antes de cerrar la integración científica.**
El [PR #4](https://github.com/M16artz/Solvencia-y-Ruina-en-Seguros-de-Automoviles/pull/4)
ya estaba fusionado. La API GitHub confirmó `state=closed`, `merged=true`,
`merged_at=2026-12-03T01:06:30Z` (2 de diciembre, 20:06:30 en Bogotá), base
`develop`, cabeza `feature/barrido-capital`, merge `152bb63`.
No se aprobó, fusionó ni modificó remotamente ningún PR. No hizo falta crear una
rama temporal: la rama real de Cael ya es ancestro de `develop`.

El camino nominal funciona y reproduce sus resultados. Los bloqueos de cierre
son funcionalidades y precondiciones ausentes, no fallos de las pruebas existentes.
Se conservaron los módulos de los compañeros; sus correcciones recomendadas se
detallan abajo. No se duplicó el análisis dentro de presentación.

## Auditoría Git y estructura

Antes de editar se ejecutaron `git status`, `git status --porcelain=v1`,
`git fetch origin --prune`, `git branch -avv`, `git branch -a --merged origin/develop`,
`git log --all --oneline --decorate` y `git show --stat 8373a4b`.
El fetch necesitó elevación porque `.git/FETCH_HEAD` no era escribible en el
sandbox; terminó correctamente. La consulta API también necesitó acceso de red.

Estado inicial: rama `feature/aplicacion-presentacion`, mismo HEAD que
`develop` y `origin/develop`. Cambios previos conservados: línea vacía inicial en
`config/oficial.json` y siete guías `00_PLAN_GENERAL.md` a
`06_MIGUEL_ARMAS_Aplicacion_Presentacion.md` sin seguimiento. No se usaron stash,
reset, checkout ni limpieza del árbol. `origin` usa SSH al repositorio indicado.

| Rama remota real | Commit | Integrada en develop |
|---|---|---|
| `feature/seguros-aleatoriedad` | `96bd8ce` | Sí, merge `0bbac5a` |
| `feature/dominio-actuarial` | `8b84e10` | Sí, merge `2ab8548` |
| `feature/distribuciones` | `6a4823a` | Sí, PR #3 `bb06839` |
| `feature/motor-simulacion` | `2c2c645` | Sí, PR #2 `eee0bfb` |
| `feature/barrido-capital` | `8373a4b` | Sí, PR #4 `152bb63` |
| `develop` | `152bb63` | Referencia de integración |
| `main` | `a3cb2cf` | Ancestro de develop; sigue en la arquitectura inicial |

Ramas locales: `develop`, `main`, `feature/aplicacion-presentacion`.
`origin/HEAD` apunta a `origin/main`. No hay rama remota de aplicación.

Se inspeccionaron implementaciones, contratos, pruebas, README, ambos JSON,
`pyproject.toml`, `requirements.txt`, `.gitignore`, decisiones H0/barrido y las
siete guías locales. La estructura tiene 30 archivos Python de producción:
aleatoriedad (generador/LCG/semillas/validación), distribuciones
(protocolo/exponencial/Gamma/validación), dominio (modelos/políticas), simulación
(motor/resultado), experimentación (escenario/resultado/barrido), análisis (solo
`__init__.py`), aplicación (casos de uso), infraestructura
(configuración/exportadores) y presentación (consola/gráficas), con sus respectivos
`__init__.py`. Además existen `main.py`, `tests/unitarios`, `tests/integracion`,
`config`, `docs` y `resultados/{tablas,graficas,validaciones}`. Se examinó el código
real: la ausencia de archivos de análisis separados no implica ausencia de toda
la estadística, pues esta ya está implementada en buena parte en `barrido.py`.

## Tabla de diagnóstico

Estado inicial → estado posterior. «Completo» significa conforme al alcance
operativo revisado; no una demostración universal para todo valor numérico.

| Archivo o módulo | Responsable | Implementación | Pruebas | Dependencias | Problemas encontrados | Acción necesaria |
|---|---|---|---|---|---|---|
| `aleatoriedad/generador.py`, `lcg.py` | Juan | Completo → completo | Verdes; secuencias conocidas, saltos y tipos | Biblioteca estándar | Sin bloqueo nominal | Conservar |
| `aleatoriedad/semillas.py` | Juan | Completo → completo | Verdes; contigüidad, período y agotamiento | LCG | Acuerdo oficial de presupuesto pendiente con Cael | Ratificar, sin cambiar algoritmo |
| `aleatoriedad/validacion.py` | Juan | Completo → completo | Verdes; chi², KS y corridas | SciPy | Sin bloqueo nominal | Exportación real verificada |
| `distribuciones/{exponencial,gamma}.py` | Katheryn | Completo → completo | Verdes; inversa, momentos, eficiencia y reproducibilidad | Generador | Rechazo Gamma con consumo sin cota determinista finita | Conservar límite operativo externo |
| `distribucion.py`, `validacion.py` | Katheryn | Parcial → parcial | Verdes para comportamiento actual | Distribuciones, statistics | Densidad no declarada en protocolo; error de varianza supone normalidad | Alinear contrato y revisar fórmula |
| `dominio/modelos.py`, `politicas.py` | Emilio | Completo → completo | Verdes; cálculo manual, saturación y ruina estricta | Biblioteca estándar | Calibración A/B provisional en H0 | Ratificar antes del informe definitivo |
| `simulacion/motor.py`, `resultado.py` | Alejandro | Completo → completo | Verdes; empates, T, posruina y trayectoria desactivada | Dominio, distribuciones, generador | Sin bloqueo del flujo nominal | Conservar motor; corregida presentación |
| `experimentacion/{escenario,resultado,barrido}.py` | Cael | Parcial → parcial | 7 originales y 4 casos de revisión nuevos verdes | Motor, dominio, semillas | Parámetros no validados entre políticas; malla incompleta; `<=` frente a `<` | Corregir precondiciones y criterio |
| `analisis/` y análisis en `barrido.py` | Cael | Parcial → parcial | Momentos, IC y casos frontera verificados | statistics, NormalDist | Falta óptimo conservador, reducción de capital y contrato de experimento | Completar reutilizando funciones |
| `aplicacion/casos_uso.py` | Miguel | Parcial → completo para resultados disponibles | Integración real, fake, reproducibilidad y exportaciones verdes | Todos los módulos | Faltaban tablas; prima pura duplicada | Resuelto; consume dominio sin añadir estadística |
| `infraestructura/configuracion.py` | Miguel | Parcial → completo | Ausentes/nulos y presupuesto inválido verificados | JSON, semillas, presupuesto de Cael | No verificaba factibilidad del presupuesto | Resuelto; clave opcional y comprobación previa |
| `infraestructura/exportadores.py` | Miguel | Parcial → completo | JSON/CSV y metadatos fuera del cwd verdes | dataclasses, csv, Git | CSV exigía columnas iguales; commit podía venir de otro cwd; faltaban versiones y árbol sucio | Resuelto; unión de columnas y contexto del repo |
| `presentacion/consola.py`, `main.py` | Miguel | Parcial → completo | CLI real y agotamiento sin traceback | argparse, aplicación | Importación desde checkout, presupuesto y resumen | Resuelto; distingue resultado puntual de conservador pendiente |
| `presentacion/graficas.py` | Miguel | Parcial → completo | PNG reales, salto probado e inspección visual | Matplotlib Agg | Interpolación sobre saltos; bandas sin identificación | Resuelto; 300 dpi, unidades y Wilson rotulado |
| Resultados oficiales finales | Cael/Miguel | Pendiente → bloqueado para cierre | Solo desarrollo ejecutado | Análisis corregido y parámetros ratificados | Dictamen de cambios de Ola 4 | Resolver, ejecutar 50.000 y regenerar entrega |
| README e integración real | Miguel | Parcial → completo | 209 verdes, ninguna omitida | Entorno existente | README obsoleto e integración permitía skip | Resuelto; no se hace merge final automáticamente |

## Revisión cuantitativa de Cael

| Punto | Resultado |
|---|---|
| Monte Carlo/barrido | Motor real por réplica; malla completa y dos políticas en el flujo de aplicación |
| Semillas/reproducibilidad | Salto modular por bloque `(capital, réplica)`; DTO idéntico con mismos parámetros y semilla |
| Emparejamiento | CRN explícito entre políticas; bloques separados entre réplicas y capitales |
| Presupuesto | 1.000 por bloque; 12.000 bloques dev, 600.000 oficial; no se duplican por política |
| Agotamiento | Reproducido con límite 1; excepción contextual; no descarta réplicas ni reutiliza bloques |
| Trayectorias | `registrar_trayectoria=False` explícito; motor no crea puntos en esa ruta |
| Ruina/error estándar | `ruinas/N` y `sqrt(p*(1-p)/N)` correctos |
| Intervalos | Wilson en DTO y normal truncado en comparación; cero ruinas tiene Wilson superior positivo |
| Capital final | `fmean` y varianza con divisor N−1; exige N≥2 |
| Tiempo condicionado | Primera ruina por trayectoria; `None` si ninguna se arruina |
| Óptimo puntual | Menor capital con `p <= umbral`; `None` si ninguno cumple |
| Óptimo conservador | Ausente; calcular Wilson no basta para seleccionar capital |
| Comparación | Diferencia emparejada fija−variable, error e IC normal; falta reducción porcentual de u* |
| Convergencia | Prefijos cada `max(1,N//20)` y punto final exacto N |
| Contratos | Reutiliza DTO, Escenario, motor y generador; falta `ExperimentoMonteCarlo.ejecutar` |
| Imports/ciclos | Análisis AST de 30 módulos, incluidos imports locales: sin ciclos explícitos ni imports random/numpy.random |

Capitales finales e indicadores se conservan para histogramas y comparación
emparejada; no se almacenan todos los eventos de cada réplica en Monte Carlo.

### Hallazgos y correcciones recomendadas

1. **Alta — conservador ausente.** `experimentacion/barrido.py::_capital_optimo`
   (233) y `capitales_optimos` (354) solo seleccionan por estimador puntual.
   Piloto: fija a 40.000 da p=.043 pero Wilson superior=.057419; variable a 10.000
   da p=.046 pero superior=.060812. Añadir selección por límite superior Wilson,
   con `None` si no cumple nadie, dentro del análisis de Cael. Publicar mediante
   los dicts existentes o acordar ampliación del contrato; no duplicarlo en consola.

2. **Alta — siniestros incompatibles aceptados.**
   `barrido.py::_validar_escenarios` (106) compara semilla, N y duplicados, pero no
   horizonte/lambda/k/theta. Prueba directa: `escenarios(config)` con N=2 y
   capital `[0]`; reemplazar lambda de variable por 1 con `dataclasses.replace`.
   El barrido lo acepta y genera comparación emparejada. Exigir igualdad de los
   parámetros de siniestros y horizonte en toda la comparación; comprobar también
   que `prima_pura` suministrada coincide con dominio. Los casos de uso de Miguel
   sí construyen actualmente parámetros iguales para ambas políticas.

3. **Media — malla incompleta provoca KeyError.**
   `barrido.py::_diferencias_emparejadas` (242) indexa ambas políticas para cada
   capital. Fija en 0 y variable en 10.000 producen `KeyError ('variable', 0.0)`.
   Validar malla completa antes de simular con `ValueError` claro, o documentar
   expresamente la comparación sobre la intersección. No descubrir el error
   después de miles de réplicas.

4. **Media — frontera del umbral.** `_capital_optimo` usa `<=`, pero la guía
   individual de Cael exige `<`. Cinco ruinas de 100 dan exactamente .05 y hoy
   califican. Acordar convención única para ambos criterios y probar la igualdad.
   Los óptimos del piloto no dependen de esta discrepancia.

5. **Media — contrato y comparación pendientes.** No existe
   `ExperimentoMonteCarlo.ejecutar` ni reducción porcentual de capital óptimo.
   La estadística real está en `barrido.py`; extraerla a `analisis/` solo si mejora
   separación, sin duplicar funciones. Manejar `None` y divisor cero al comparar
   capitales. Conservar DTO compartidos y coordinar cualquier ampliación.

6. **Media — justificación insuficiente del presupuesto.**
   `docs/decisiones_barrido.md`, «Justificación de 1000», infiere probabilidad
   despreciable de un z empírico. Ni el máximo observado ni z=14,09 demuestran
   esa cola: llegadas Poisson y rechazos Gamma no tienen cota determinista finita
   en el modelo ideal. Mantener límite operativo y fallo explícito; retirar la
   afirmación no probada o aportar cota de cola con hipótesis claras. Registrar
   acuerdo Juan/Cael. No extender bloques al vuelo: invadiría el siguiente.
   `test_presupuesto_cubre_el_consumo_real_y_es_factible` verifica una muestra y
   el período, no una garantía universal. Esta revisión no ratifica el acuerdo
   pendiente en nombre de los responsables.

7. **Media — rendimiento.** Proyección oficial: 383,54 s (6,39 min), sobre la
   puerta de 3–5 min de la guía de Cael. Perfilar y/o evaluar ProcessPoolExecutor
   conservando asignación global de bloques y orden determinista. No ejecutar un
   barrido separado por escenario reiniciando índices: podría solapar subflujos.
   Miguel no cambió el algoritmo de experimentación durante la revisión.

8. **Baja — contrato de densidad.**
   `distribuciones/distribucion.py::Distribucion` no declara `densidad_teorica`,
   aunque `validacion.py::validar_distribucion` la exige. Ambas implementaciones
   reales sí la ofrecen. Katheryn debe coordinar protocolo extendido o interfaz
   específica; no modificar el contrato unilateralmente.

9. **Media — error estándar de varianza.**
   `distribuciones/validacion.py::validar_distribucion` usa
   `sqrt(2)*S²/sqrt(N-1)`, aproximación normal. Exponencial y Gamma no son normales.
   Para muestra iid, `Var(S²)=(mu4-((N-3)/(N-1))*sigma4)/N`: depende del cuarto
   momento central. Katheryn debe revisar el cálculo o etiquetarlo como
   aproximación normal; no usarlo como precisión validada de Gamma. No afecta
   a la varianza muestral del capital final calculada por Cael.

10. **Pendiente científico — calibración.** `docs/decisiones_h0.md` declara A/B
    provisionales, no De Vylder. Emilio/Cael deben ratificar parámetros y alcance
    sintético antes del informe final. No se alteraron los JSON del usuario ni
    se fingió una calibración realizada.

## Pruebas y piloto

El primer `python -m pytest -q`, con `C:\Python314\python.exe`, no arrancó:
`No module named pytest`. Se encontró `.venv` existente y se usó su intérprete,
sin instalar ni actualizar dependencias.

| Ejecución | Exitosas | Fallidas | Omitidas | Tiempo |
|---|---:|---:|---:|---:|
| Original, antes de editar | 158 | 0 | 0 | 47,97 s |
| Tras cambios y corrección CSV | 209 | 0 | 0 | 47,04 s |

Una prueba nueva detectó columnas adicionales de Gamma que el CSV original no
admitía (50 nuevas pasaron, 1 falló). Se corrigió con unión ordenada de columnas;
la suite completa posterior pasó. La integración real ahora importa el barrido
obligatoriamente, sin `pytest.importorskip`. Los cuatro casos adicionales de
revisión verifican 0, 5 y 100 ruinas de 100 y rechazo de N=1, incluyendo media,
varianza N−1, tiempo condicionado, convergencia y `None` cuando no hay óptimo.

Entorno: Python 3.14.4, pytest 9.2.0, NumPy 2.5.5, SciPy 1.18.1,
Matplotlib 3.11.2, pandas 3.1.1. No se probó una matriz completa Python 3.11–3.14.

Piloto inicial: `config/dev.json`, semilla 12345, N=1.000, 12 capitales y dos
políticas, T=5, lambda=20, Gamma(2,1500). **24.000 réplicas en 7,6707942 s**,
solo simulación, sin errores de agotamiento. Evidencia local cruda:
`resultados/revision_ola4/piloto.json`, ignorado por Git.

| Capital USD | Ruinas fija / 1.000 | Ruinas variable / 1.000 |
|---:|---:|---:|
| 0 | 836 | 506 |
| 10.000 | 387 | 46 |
| 20.000 | 164 | 16 |
| 30.000 | 72 | 13 |
| 40.000 | 43 | 11 |
| 50.000 | 13 | 5 |
| 60.000 | 7 | 1 |
| 70.000 | 3 | 1 |
| 80.000 | 0 | 0 |
| 90.000 | 0 | 0 |
| 100.000 | 0 | 0 |
| 110.000 | 0 | 0 |

Cero ruinas no significa riesgo nulo: Wilson 95 % para N=1.000 da superior
`0,00382675849`; el normal degenerado no certifica ausencia de riesgo.

| Política | Óptimo puntual de producción | Menor capital con Wilson superior < 5 %, inspección del piloto |
|---|---:|---:|
| Fija | 40.000 USD | 50.000 USD |
| Variable | 10.000 USD | 20.000 USD |

La última columna es inspección de las filas, no un campo implementado por el
barrido. Los óptimos se restringen a la malla; no son óptimos continuos ni
resultados oficiales de 50.000 réplicas.

Proyección: `7,6707942 × 50 = 383,54 s` para 1.200.000 réplicas. Reservar unos
7–10 min con exportación como margen operativo en esta máquina, sujeto a carga
y tamaño JSON; no es medición oficial. El presupuesto oficial reserva 600.000.000
uniformes únicos (27,94 % del período), usados por dos políticas emparejadas.

## Entregables de Miguel

Se ejecutaron los cuatro comandos reales de README con destino
`resultados/piloto_ola5`: **11 archivos de tablas/metadatos, 2 JSON de validaciones
y 53 PNG**, sin datos fake. El DTO de `barrido.json` coincide exactamente con el
piloto inicial. Segunda simulación: 7,4949897 s; simulación y exportación hasta
antes de escribir los JSON finales: 15,4597569 s. Fechas y tiempos cambian por diseño.

Se abrieron e inspeccionaron visualmente riesgo y trayectorias: leyendas,
unidades, umbral, bandas Wilson y saltos verticales correctos. Todas las figuras
se guardan a 300 dpi, backend Agg sin ventanas.

LCG con semilla prefijada: chi²=24,352 (p=.182995), KS=.00974785 (p=.296104),
corridas z=1,471247 (p=.141224); no se rechaza H0 a 5 % ni a 1 %. Esto no prueba
matemáticamente independencia del generador.

JSON incorpora fecha UTC, commit, indicador de cambios locales, semilla,
parámetros, versiones y tiempos. `cambios_locales=true` advierte que el commit
solo no reproduce un árbol sin commit. CSV deja `None` vacío; JSON conserva `null`.
Las tablas usan los intervalos de Cael, sin fórmulas nuevas en presentación.

Pendiente para cierre definitivo: correcciones de Cael, ratificación científica,
corrida oficial y regeneración de tablas/gráficas con sus resultados. No se
etiquetó el piloto como oficial, no se fusionó a main ni se publicó nada. Los
cambios de Miguel quedan locales y revisables en su rama; se conservan las siete
guías y el cambio previo de configuración.
