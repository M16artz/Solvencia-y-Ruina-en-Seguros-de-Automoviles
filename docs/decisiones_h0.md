# Decisiones H0 — propuesta pendiente de aprobación

- Parámetros: ver config/oficial.json; dev solo cambia N.
- Escenario sintético: 20 siniestros/año, Gamma(2,1500 USD), prima pura 60000 USD/año, fija 72000 USD/año.
- A y B calibrados mediante aproximación de De Vylder (ruina última \(\psi^*_\infty = 0.05\) sobre la malla positiva `10000..110000` USD, ajuste log-log aproximado): \(A \approx 32874.606025\), \(B \approx -1.136498\) (`python main.py calibrar-de-vylder`). Sustituye la referencia provisional anterior (\(B = -1.25\), \(A = 0.2 \cdot 50000^{1.25}\)).
- Malla: 0 a 110000 USD cada 10000; ampliar/refinar tras piloto si hace falta.
- Continuar hasta T tras primera ruina; reserva <=0 satura recargo variable a 1. Ruina estrictamente negativa.
- Empate siniestro/cambio anual: procesar siniestro primero y luego recalcular prima (excepto en T, donde termina).
- Semilla 12345 fijada antes de validar. Juan y Cael deben acordar subflujos no solapados, presupuesto de uniformes y control de agotamiento; misma semilla base NO significa reiniciar cada réplica.
- Comparación: números aleatorios comunes entre políticas si se documenta el emparejamiento, sin solapamiento entre réplicas; Wilson para criterio conservador, normal como referencia del informe.
- Horizonte en años, montos USD, probabilidades en [0,1].
- Aprobar parámetros y contratos antes del primer merge. No cambiar contratos sin acuerdo.

## Contratos adicionales propuestos para cerrar huecos del plan

- Juan: `LCG(semilla)`; `validar_lcg(muestra, alfa, clases)` devuelve resultados serializables (dataclass/lista/dict).
- Katheryn: `validar_distribucion(distribucion, cantidad)` devuelve dict con `muestra`, `x`, `densidad` y métricas; la densidad la calcula su módulo.
- Alejandro: `MotorSimulacion()` sin argumentos; método simular conforme al plan.
- Cael: importar `Escenario` de experimentacion/escenario.py y DTO de experimentacion/resultado.py; `barrer_capital(escenarios)` devuelve ResultadoBarrido. Tipos de política `fija`/`variable`; conservar capitales_finales y convergencia como tuplas. `ic_inferior` y `ic_superior` corresponden a Wilson; incluir IC normal en comparacion o ampliar DTO por acuerdo. `capitales_optimos` y `comparacion` son dicts serializables.
- Los contratos generados son archivos reales compartidos; los responsables amplían sus archivos sin redefinir las clases.
- Los comandos científicos requieren los módulos reales. No se publican resultados fake como oficiales.
