# Entrega de implementación — Ola 5, Miguel Armas

## 1. Rama y preparación

Rama de trabajo: `feature/aplicacion-presentacion`.
Se comprobaron los cambios locales y se ejecutó `git fetch origin --prune`.
`develop`, `origin/develop` y la base de la rama siguen en
`152bb6356352e01469fb7cada22d49592fc8e621`: develop ya estaba actualizado y no
había commits nuevos que incorporar. No se repitió la auditoría completa.

Se preservaron las implementaciones anteriores, las siete guías locales sin
seguimiento y la línea vacía previamente añadida por el usuario a
`config/oficial.json`. No se usaron stash/reset ni se cambió de rama. No se hicieron
commits, push, merge local/remoto, ni apertura o aprobación de PR.

## 2. Archivos revisados

Se leyó el contenido real de todos los componentes solicitados:

- `src/seguros/aplicacion/casos_uso.py`.
- `src/seguros/infraestructura/configuracion.py`, `exportadores.py`.
- `src/seguros/presentacion/consola.py`, `graficas.py`.
- `tests/unitarios/test_infraestructura.py`, `test_ola5.py` y pruebas adicionales existentes.
- `tests/integracion/test_flujo_completo.py`.
- `config/dev.json`, `config/oficial.json`, `main.py`, `README.md`.

Se consultaron las entradas del barrido/DTO para reutilizar su interfaz, sin
modificar experimentación, análisis, dominio, simulación, distribuciones o LCG.

## 3. Funcionalidades conservadas

Ya existían la carga/validación básica de JSON, LCG y validaciones reales de
distribuciones, el armado de escenarios comunes, el barrido Monte Carlo,
trayectorias con motor real, exportadores de dataclasses, gráficas Agg de riesgo,
capital final/convergencia, control contextual de agotamiento y pruebas de
reproducibilidad. Se reutilizaron esas funciones y sus contratos.

La continuación no rehízo el motor ni la estadística; amplió la coordinación,
los datos de procedencia, la presentación y sus verificaciones.

## 4–6. Cambios, archivos y justificación

| Archivo | Estado en la entrega | Cambio y propósito |
|---|---|---|
| `aplicacion/casos_uso.py` | Modificado | Contexto de configuración/tipo de corrida; Monte Carlo individual delegado al barrido real; exportación de capitales por réplica; limitaciones explícitas; rechazo de corrida vacía |
| `infraestructura/configuracion.py` | Modificado | Mensajes por campo y JSON mal formado; reutiliza prima pura del dominio; mantiene prevalidación de presupuesto y parámetros científicos |
| `infraestructura/exportadores.py` | Modificado | N, ruta y huella de parámetros, tipo piloto/oficial/exploratoria, serialización NumPy/anidada, CSV heterogéneo, rechazo de no finitos antes de sobrescribir |
| `presentacion/consola.py` | Modificado | Informa operación/configuración/N/semilla/resultados/destino/limitaciones; añade `monte-carlo` y `--tipo`; destino por defecto separado por tipo |
| `presentacion/graficas.py` | Modificado | Paleta fija por política, estilo común, leyendas descriptivas, umbral de ruina identificado, validación de datos vacíos/incompletos y cierre incluso si falla escritura |
| `tests/unitarios/test_infraestructura.py` | Ampliado | Tipos/rangos, JSON mal formado, consistencia dev/oficial, NumPy/DTO/anidados, no finitos, filas vacías y metadatos |
| `tests/integracion/test_flujo_completo.py` | Ampliado | Todas las salidas con dev real, dos barridos iguales, escenario individual, resultado vacío y óptimo None con datos opcionales ausentes |
| `tests/unitarios/test_graficas.py` | Nuevo en esta continuación | Las siete categorías, PNG 300 dpi, cierre, paleta estable y errores de entrada/escritura |
| `tests/unitarios/test_ola5.py` | Creado en intervención anterior y ampliado | Mantiene pruebas previas; comprueba que CSV de validación sea resumen sin muestras enormes |
| `tests/unitarios/test_revision_barrido.py` | Creado anteriormente y conservado | Casos frontera de agregación; no modifica módulos de Cael |
| `main.py` | Cambio previo conservado | Punto de entrada sencillo que permite ejecutar el checkout sin instalación editable |
| `README.md` | Actualizado | Arquitectura, comandos reales, metadatos, salida piloto/oficial, pruebas, límites y escenario individual |
| `docs/revision_ola4_ola5.md` | Informe previo conservado | Registro histórico de auditoría; sus tiempos/conteos corresponden a la intervención anterior |
| `docs/entrega_ola5.md` | Nuevo | Esta entrega, integración posterior y propuestas de commits/PR |
| `config/dev.json` | Revisado, sin modificación | Conserva N=1.000 y todos los parámetros acordados |
| `config/oficial.json` | Revisado; cambio previo del usuario intacto | Conserva N=50.000; solo difiere de dev en N a nivel JSON |

El exportador genérico conserva estructuras anidadas como JSON en celdas CSV.
Las tablas científicas de resumen seleccionan sus columnas explícitamente; las
muestras completas/densidades quedan en los JSON, y los capitales finales se
ofrecen también en una tabla por réplica. Esto evita pérdida silenciosa de datos
y celdas enormes en el resumen de validación.

Los óptimos puntuales `None` se exportan como `null` en JSON y celda vacía con
`estado=sin_capital_en_malla` en CSV. El criterio conservador ausente se identifica
en `metadatos.limitaciones`, sin asignarle un supuesto valor `None`.

## 7. Pruebas y comandos ejecutados

Se usó el entorno virtual existente; no se instalaron dependencias.

```powershell
.venv\Scripts\python.exe -m pytest -q
```

Resultado real: **265 passed in 57.05s; 0 fallos y 0 omisiones**.
Tras detectar y ajustar el resumen CSV durante la lectura de artefactos, se
ejecutó además `test_ola5.py::test_comandos_reales_y_exportacion`: **1 passed in
4.82s**. Se volvió a generar la validación y se comprobó la lectura de todos los
CSV/JSON/PNG. Ninguna prueba existente se eliminó o desactivó.

Se ejecutaron con éxito los seis comandos solicitados: `--help`,
`verificar-config`, `validar-lcg`, `validar-distribuciones`, `trayectorias`,
`ejecutar`, usando `.venv\Scripts\python.exe main.py ...`. También se ejecutó:

```powershell
.venv\Scripts\python.exe main.py monte-carlo --config config/dev.json --politica variable --capital 50000 --salida resultados/piloto_individual
```

El escenario individual produjo 3 ruinas/1.000, p=.003 y Wilson
[.00102078, .00878301]. No coincide necesariamente con la fila del barrido
completo: el bloque se asigna por posición del capital en la malla, y en una
malla unitaria esa posición es 0. Su reproducibilidad se prueba entre ejecuciones
equivalentes, sin mezclar estrategias de asignación de subflujos.

Las pruebas de gráficas verifican siete categorías, DPI, cierre normal y ante
error, y colores aunque solo aparezca una política. La integración real cubre
24.000 capitales finales y las 53 figuras, con N=1.000 en cada escenario.
La inconsistencia dev/oficial se comprueba sin cambiar sus valores.

Los tres defectos de Cael no se consideran resueltos por estas pruebas verdes:
el flujo común construye entradas compatibles; no certifica el validador general
de experimentación. Su regresión se verificará sobre el PR de seguimiento.

## 8. Ejecución piloto

Configuración `config/dev.json`, N=1.000, semilla 12345; 12 capitales × dos
políticas = **24.000 réplicas**. Tipo explícito `piloto`.

- Simulación: **7,5932122 s**.
- Simulación y exportación medidas hasta antes de escribir JSON finales: **17,0644618 s**.
- Proyección lineal oficial: `7,5932122 × 50 = 379,66 s`, unos **6,3 minutos
  solo de simulación**, más exportación. No es una corrida oficial ni garantiza
  ese tiempo; la carga de máquina, tamaño de salida y cambios de Cael pueden variarlo.
- Igualdad exacta de `resultado` con el piloto de la revisión previa.
- Dos ejecuciones reales equivalentes en integración también producen DTO iguales.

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
| 80.000–110.000 (cada 10.000) | 0 en cada capital | 0 en cada capital |

Óptimos puntuales disponibles: fija 40.000 USD, variable 10.000 USD. No se
calcularon óptimos conservadores en la aplicación. Cero ruinas no significa
riesgo cero: el Wilson superior para 0/1.000 es aproximadamente .00382676.
Estos resultados están restringidos a la malla y no son resultados definitivos.

LCG: no se rechaza H0 en chi², KS o corridas a 5 % ni 1 % con la semilla
prefijada. Exponencial: media muestral .0497682 años, teórica .05 años; Gamma:
media muestral 2981,36 USD, teórica 3000 USD. El error estándar de varianza del
módulo de validación se conserva con la limitación de aproximación normal ya
documentada; no se modificó el módulo de Katheryn.

## 9. Archivos generados

Destino principal: `resultados/piloto/`. Total: **8 CSV, 6 JSON y 53 PNG**.
Todos se reabrieron con sus lectores correspondientes; los CSV tienen filas y
las 53 imágenes se verificaron como PNG a 300 dpi. Riesgo y trayectorias fueron
inspeccionados visualmente. Los demás tipos tienen generación/DPI/cierre probados.

```text
resultados/piloto/
  tablas/
    barrido.csv                 # 24 escenarios, Wilson y normal
    barrido.json                # DTO completo y metadatos
    capitales_finales.csv        # 24.000 filas, indice de replica desde 0
    capitales_optimos.csv        # criterio puntual, estado explicito
    comparacion.csv             # 12 diferencias emparejadas
    comparacion.json
    convergencia.csv             # 480 prefijos
    metadatos.json
    trayectorias.csv
    trayectorias.json
    validacion_distribuciones.csv
    validacion_lcg.csv
  graficas/
    lcg.png
    exponencial.png
    gamma.png
    trayectorias.png
    riesgo.png
    capital_0.png ... capital_23.png
    convergencia_0.png ... convergencia_23.png
  validaciones/
    lcg.json
    distribuciones.json
```

El índice i de capital/convergencia corresponde a `resultado.resultados[i]`.
Los títulos identifican política y capital; los colores son fija azul y variable
naranja. Las trayectorias muestran saltos en el instante del siniestro y umbral
U=0 USD. Las curvas de riesgo muestran Wilson 95 % y umbral 5 %.

Se conservan salidas anteriores en sus directorios, sin borrarlas. Los artefactos
CSV/JSON/PNG están ignorados por Git y no se han publicado. Los metadatos registran
`cambios_locales=true`; para reproducir el código completo se deben conservar los
cambios o confirmar posteriormente un commit, además de parámetros/semilla/versiones.
Los tiempos/fechas se excluyen de la comparación de reproducibilidad numérica.

## 10–11. Bloqueos y componentes listos

Listos para revisión e integración: configuración, exportadores, siete categorías
de gráficas, CLI, validaciones, trayectorias, Monte Carlo individual y barrido con
comparación sobre la misma configuración, pruebas y documentación.

Pendientes exclusivos del seguimiento de Cael:

1. **Capital conservador:** aplicación/CLI exportan resultados disponibles y
   avisan de ausencia. Cuando exista el contrato real se conectarán CSV/resumen
   a ese campo, sin recalcularlo en presentación. El JSON completo ya preserva
   todos los campos que entregue el DTO.
2. **Parámetros incompatibles:** el caso de uso existente arma ambas políticas
   a partir del mismo conjunto de parámetros. Sigue bloqueada la garantía de
   rechazo para cualquier conjunto externo de escenarios incompatibles.
3. **Mallas incompletas:** la aplicación crea la malla común; la comparación
   general de mallas externas dispares sigue pendiente del barrido. No se añadió
   un filtro que esconda entradas o convierta el KeyError en un resultado válido.

Ninguno impide generar las curvas, intervalos y tablas actuales de desarrollo.
El cierre científico y los resultados definitivos esperan esas correcciones.

## 12. Integración posterior del PR de seguimiento

Estos pasos son instrucciones futuras, no acciones realizadas. Primero revisar
el PR y confirmar su rama/esquema reales; no asumir un nombre o forma del campo
conservador. Conservar los cambios locales mediante los commits seleccionados
antes de integrar. No usar `git add .`: hay guías y cambios previos del usuario.

Después de que Cael haya integrado su seguimiento en develop:

```powershell
git status
git fetch origin --prune
git switch develop
git merge --ff-only origin/develop
git switch feature/aplicacion-presentacion
git merge develop
.venv\Scripts\python.exe -m pytest -q
```

Si el avance no es fast-forward o hay conflictos, revisarlos sin reset ni
sobrescribir cambios. Adaptar únicamente la lectura del contrato de Cael en
`casos_uso.py` y el resumen de consola: retirar la limitación conservadora solo
cuando el campo exista. Añadir las pruebas siguientes sobre el esquema definitivo:

- Selección conservadora del menor capital; `None` si ninguno cumple, distinto
  de campo ausente; convención de frontera del umbral según acuerdo.
- Rechazo de horizonte/lambda/k/theta incompatibles antes de simular, sin
  comparación emparejada inválida.
- Mallas incompletas: resultado o error explícito según el contrato acordado,
  sin KeyError accidental.
- Cero ruinas mantiene Wilson superior positivo; parámetros compatibles conservan
  reproducibilidad, semillas/subflujos y trayectoria desactivada.

Repetir los cuatro comandos piloto en **un destino nuevo**, por ejemplo
`--salida resultados/piloto_seguimiento`, para no mezclar archivos antiguos.
Comparar los resultados y medir nuevamente antes de la corrida oficial. No
reutilizar cifras anteriores si el PR cambia semillas, presupuesto o algoritmo.

## 13. Comandos oficiales preparados, no ejecutados

Una vez resueltos los pendientes y ratificados los acuerdos científicos:

```powershell
.venv\Scripts\python.exe main.py verificar-config --config config/oficial.json
.venv\Scripts\python.exe main.py validar-lcg --config config/oficial.json --tipo oficial
.venv\Scripts\python.exe main.py validar-distribuciones --config config/oficial.json --tipo oficial
.venv\Scripts\python.exe main.py trayectorias --config config/oficial.json --tipo oficial
.venv\Scripts\python.exe main.py ejecutar --config config/oficial.json --tipo oficial
```

Destino por defecto: `resultados/oficial/`; N=50.000 por escenario. El tipo es
explícito, independiente del nombre de carpeta o del número de réplicas.
No se cambió ningún parámetro científico ni se ejecutaron esas 50.000 réplicas.

## 14. Propuesta de commits Conventional Commits

Propuestas, sin ejecutar `git add` ni `git commit`:

1. `feat(aplicacion): completar casos de uso y trazabilidad de corridas` — casos
   de uso, configuración/exportadores, main y CLI; incorpora también mejoras previas.
2. `feat(presentacion): unificar graficas cientificas y validar datos de entrada`
   — gráficas, paleta, unidades y cierre seguro.
3. `test(ola5): verificar serializacion graficas y flujo real reproducible` —
   infraestructura, gráficas, Ola 5, revisión del barrido e integración.
4. `docs(ola5): documentar piloto entrega y seguimiento de analisis` — README y
   ambos informes, manteniendo el anterior como historia.

No incluir automáticamente las siete guías locales, la línea vacía del usuario
en oficial ni artefactos ignorados. Revisar el diff de cada grupo antes del commit.

## 15. Propuesta de Pull Request de Ola 5

**Título:** `feat: completar aplicacion infraestructura y presentacion de Ola 5`

**Base propuesta:** `develop`. **Cabeza:** `feature/aplicacion-presentacion`.

**Descripción propuesta:**

> Completa el flujo de aplicación desde configuración hasta CSV/JSON y siete
> categorías de gráficas a 300 dpi, reutilizando motor, generadores y estadística
> integrados. Añade Monte Carlo individual, identificación explícita piloto/oficial,
> metadatos de reproducibilidad, capitales finales por réplica, manejo de salidas
> vacías y presentación coherente por política.
>
> Validación: 265 pruebas verdes sin omisiones; verificación posterior de exportación
> y lectura de todos los artefactos. Piloto real de 24 escenarios × 1.000 réplicas,
> numéricamente reproducible; 8 CSV, 6 JSON y 53 PNG en resultados/piloto. Simulación
> 7,59 s; proyección oficial ~6,3 min más exportación. No se ejecutaron 50.000 réplicas.
>
> Pendientes externos: capital conservador y validación general de parámetros/mallas
> en el PR de seguimiento de Cael. La aplicación mantiene esas limitaciones
> explícitas y no duplica cálculos de análisis. Se requiere verificar su contrato
> y repetir piloto antes de cerrar la corrida oficial.

No se ha abierto este PR ni se han publicado los cambios.
