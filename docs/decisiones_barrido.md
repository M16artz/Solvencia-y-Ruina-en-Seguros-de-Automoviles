# Decisiones del barrido de capital (Cael)

Documento complementario de `docs/decisiones_h0.md`; no lo modifica. Registra las
decisiones cuantitativas tomadas al implementar
`src/seguros/experimentacion/barrido.py` (`barrer_capital`).

## 1. Presupuesto de uniformes por replica

**Decision: `UNIFORMES_POR_REPLICA = 1000`.**

Cada replica consume su propio bloque de uniformes del LCG mediante
`PresupuestoSemillas` y `crear_subflujo` (Juan). El bloque debe ser una cota
superior conservadora del consumo real para llegar a `T` sin agotarse.

### Estudio empirico

Se midio el consumo real con los parametros oficiales
(`lambda = 20`, `T = 5`, `Gamma(2, 1500)`), 20 000 replicas por politica, semilla
base 12345 y el camino de produccion (`crear_subflujo` + `MotorSimulacion` con las
distribuciones reales):

| Estadistico | Valor |
|---|---|
| media | 395.02 |
| desviacion estandar | 42.94 |
| minimo | 223 |
| cuantil 0.99 | 501 |
| cuantil 0.999 | 540 |
| cuantil 0.9999 | 575 |
| maximo observado | 588 |

El consumo fue identico para `fija` y `variable`: el proceso de llegadas y la
aceptacion-rechazo de la Gamma no dependen de la politica de primas.

Script reproducible (ejecutado con `.venv`):

```python
from seguros.aleatoriedad.semillas import PresupuestoSemillas, crear_subflujo
from seguros.dominio.modelos import ParametrosSimulacion
from seguros.dominio.politicas import PoliticaPrimaFija
from seguros.simulacion.motor import MotorSimulacion

parametros = ParametrosSimulacion(50000.0, 5.0, 20.0, 2.0, 1500.0)
presupuesto = PresupuestoSemillas(1, 20000, 5000)  # holgado solo para medir
motor = MotorSimulacion()
politica = PoliticaPrimaFija(72000.0)
consumos = []
for replica in range(20000):
    generador = crear_subflujo(12345, 0, replica, presupuesto)
    motor.simular(parametros, politica, generador)
    consumos.append(generador.consumidos)
```

### Justificacion de 1000

- 2.53x la media (395.02) y 1.70x el maximo observado (588).
- `z = (1000 - 395.02) / 42.94 = 14.09`: la cola relevante es de tipo geometrico
  (aceptacion-rechazo), por lo que la probabilidad de agotamiento por replica es
  despreciable frente a las 600 000 replicas de la corrida oficial.
- Factibilidad del periodo del LCG (2 147 483 646):

| Corrida | Subflujos | Consumo maximo | Fraccion del periodo |
|---|---|---|---|
| dev (1000 replicas) | 12 000 | 12 000 000 | 0.56% |
| oficial (50 000 replicas) | 600 000 | 600 000 000 | 27.94% |

### Control de agotamiento

Si un bloque no alcanza, `barrer_capital` lanza `ErrorPresupuestoAgotado` con el
escenario y la replica. Nunca se reutilizan uniformes de otro subflujo ni se
reinicia la semilla por replica.

### Pendiente de acuerdo

`docs/decisiones_h0.md` (linea 9) pide que Juan y Cael acuerden el presupuesto.
Este documento deja la propuesta y la evidencia; el valor es un parametro
(`barrer_capital(..., uniformes_por_replica=...)`) y no una constante oculta.

## 2. Emparejamiento de politicas

**Decision: numeros aleatorios comunes por capital inicial.**

A igual capital, `fija` y `variable` consumen el mismo subflujo replica a replica
(indice de flujo = posicion del capital en la malla ordenada). Los subflujos siguen
siendo disjuntos entre replicas y entre capitales. El emparejamiento es deliberado,
se declara en `comparacion["emparejamiento"]` y habilita la diferencia emparejada
por capital (`comparacion["diferencias_emparejadas"]`), con su intervalo normal.

## 3. Intervalos de confianza

- `ResultadoExperimento.ic_inferior` / `ic_superior`: **Wilson** (criterio
  conservador, como pide `docs/decisiones_h0.md`).
- `comparacion["por_politica"][politica]["ic_normal_por_capital"]`: intervalo
  normal de referencia para el informe.

## 4. Capital optimo

`capitales_optimos["por_politica"][politica]` es el menor capital de la malla con
`probabilidad_ruina <= umbral_ruina` (por defecto 0.05, o el valor del config si se
pasa a `barrer_capital`). Si ningun capital cumple, el valor es `None`.

## 5. Reproducibilidad

- Misma semilla base y mismos escenarios producen exactamente el mismo
  `ResultadoBarrido` (lo verifica `test_integracion_real` con `a == b`).
- `comparacion["presupuesto"]` guarda el resumen del `PresupuestoSemillas` usado en
  cada corrida (subflujos, consumo, fraccion del periodo).
