# ACTUARIA LAB
Implementación local sobre `feature/aplicacion-presentacion`; conservar cambios previos. Estrategia: ask-on-risk; sin push, PR ni merge remoto.
Verificación: pytest (.venv), Vitest, TypeScript, ESLint, build Vite y Playwright. Espejo Engram pendiente: herramientas no disponibles.

## Specs

S1. «Comienza inspeccionando el repositorio y construye progresivamente una aplicación funcional conectada al motor científico real.» «Conserva los cambios existentes.»

S2. «La dirección de dependencias debe ser: Frontend → API → Aplicación → Motor científico.» «No modificar contratos compartidos sin autorización.» «No generar resultados ficticios.»

S3. «Define una API versionada bajo el prefijo `/api/v1`.» «Genera documentación OpenAPI y tipos TypeScript derivados de sus contratos para reducir inconsistencias entre frontend y backend.» «Valida los límites de las solicitudes para impedir ejecuciones accidentalmente gigantes.»

S4. «No construir una plantilla genérica con tarjetas idénticas y un menú lateral convencional.» «Las explicaciones y controles principales deben estar en español.» «Utiliza fuentes locales con licencias apropiadas para garantizar funcionamiento sin Internet.»

S5. «La interfaz debe reproducir información registrada por el algoritmo real.» «Si el módulo científico no expone información intermedia, identificar qué instrumentación necesita y solicitar autorización antes de modificar sus contratos.»

S6. «Genera la trayectoria una vez y reproduce localmente sus eventos.» «Mantener registrada la ocurrencia histórica de ruina aunque la reserva vuelva a ser positiva.»

S7. «Los datos oficiales deben cargarse desde resultados previamente generados.» «No implementar el capital óptimo conservador en presentación.» «No ocultar limitaciones de los módulos pendientes.»

S8. «Implementar un modo especial para proyección universitaria.» «Respeta prefers-reduced-motion y permite desactivar animaciones.»

S9. «Ejecuta las pruebas Python existentes y verifica que continúen funcionando.» «No elimines pruebas ni ocultes fallos para conseguir resultados exitosos.» «Capturas de las principales pantallas.»

S10. «Script de arranque para Windows.» «Script de arranque para Linux.» «Procedimiento para ejecutar la versión de presentación.» «La consola existente debe seguir funcionando.»

## Tasks

- T1 / S1,S2 / inline, inspección iniciada antes de recibir ODD / verificado: rama 152bb63, fetch actualizado, 265 pruebas iniciales; sin commit.
- T2 / S2,S3 / inline + recheck independiente / verificado: API, límites y contratos; suite final 294 verdes incluye 29 tests API; commit `eca4d31`.
- T3 / S4,S5 / inline + recheck independiente / verificado para capacidades disponibles; Gamma individual bloqueado por autorización pendiente, 501 explícito; commit `43a13f9`.
- T4 / S6 / inline + recheck independiente / verificado: navegación reversible, POST único y ruina con recuperación; commit `43a13f9`.
- T5 / S7 / inline + recheck independiente / verificado: Monte Carlo, archivos y riesgo; conservador/oficial final pendientes del equipo; commits `eca4d31`, `43a13f9`.
- T6 / S8,S9,S10 / inline, delegado verify_lab por riesgos 4/5 y suites largas / verificado Windows, Linux no ejecutado; 7 Vitest, 294 Python, build/lint/TS y recheck E2E 2/2, cuatro capturas; código `43a13f9`, evidencia en commit `docs(lab): record verification and scientific limitations`.

## Log

L1. Solicitud original recibida antes de las instrucciones ODD: «ACTUARIA LAB — Implementación Full Stack del laboratorio científico interactivo». Su texto completo se conserva en la conversación del usuario; las citas de alcance implementable están en Specs. El seguimiento se añadió al recibir la instrucción ODD y no se atribuye retroactivamente a las primeras escrituras.

L2. Evidencia inicial: múltiples modificaciones previas de Ola 5 y guías sin seguimiento. Se conservaron. HEAD, develop y origin/develop = 152bb63. Fetch requirió permiso para FETCH_HEAD. Sin correcciones posteriores de Cael en referencias remotas. Pendientes: conservador, frontera < frente a <=, validación de parámetros/malla, presupuesto y ratificación A/B.

L3. Suite inicial real: 265 passed in 104.49s. Python global no tiene pytest; se reutiliza .venv Python 3.14.4. Primeras pruebas API: 23 passed in 7.17s; una advertencia upstream de Starlette/HTTPX, no omitida.

L4. Pregunta pendiente: autorización de observador opcional Gamma. Hasta responder, no se modifica el módulo ni se reconstruyen candidatos. Endpoint trazado devuelve 501 explícito. Exponencial usa un decorador del protocolo existente que registra uniformes reales.

L5. Dependencias: instalación inicial npm bloqueada por red/caché; reintentada con permiso. Instalación de herramientas detectó peers incompatibles con TypeScript 7; se selecciona TS 5.9.3 y ESLint 9 sin --force ni --legacy-peer-deps.

L6. Risk: item 4 (exclusión mutua del experimento y caché en memoria); item 5 (dependencias, lockfiles y arranque local). Verificación independiente al terminar los propios checks. No cambia algoritmos/DTO científicos compartidos. Skills resueltas mediante catálogo de la sesión; no existe .atl/skill-registry.md. Engram y gentle-ai no disponibles; espejo y evaluación nativa pendientes, sin fabricar aprobación.

L7. Previsión de entrega: más de 400 líneas autorales; unidades por comportamiento. Ninguna publicación autorizada. No se incluirán modificaciones previas del usuario en commits de la aplicación sin atribución de alcance.

L8. API ampliada con contratos HTTP tipados de capitales y diferencias emparejadas, referencia /docs sin CDN, validaciones guardadas y eventos contables. Fuente científica y DTO del equipo sin cambios. Frontend usa tipos nativos de Plotly, fuentes locales y caché TanStack; reproducción Zustand independiente de datos científicos. Registro de verificación y guía local creados.

L9. Verificación propia tras mejoras: TypeScript strict, ESLint y 7 pruebas Vitest verdes. API: 27 verdes y un fallo de prueba de procedencia con separadores Windows; se normalizó la ruta pública con as_posix, pendiente recheck. No se interpreta ese fallo como motor científico incorrecto. E2E del recorrido completo: 1 passed in 12.4s. Cuatro comprobaciones adicionales de modos/reflujo/presentación pasaron en una ejecución previa que falló en la suposición de semilla del primer test; se mantiene la evidencia del fallo y su corrección.

L10. Verificación independiente (odd-verify, gpt-6.1-sol/medium): carrera de retención reproducida, desajuste de entrada E2E durante navegación diferida, y mapa corregido. Una sola tanda de corrección; test de retención RED 404 → GREEN 200 con los 12 IDs originales. Recheck acotado sin nueva auditoría: 294 Python verdes, 2 E2E dirigidos verdes, build final verde; no quedan esos bloqueos. Suite inicial aislada 292 verdes/1 fallo por ausencia de .git documentada, sin ocultar ni cambiar prueba existente. Linux y lectores de pantalla reales no probados.

L11. Artículos de entrega local: guía docs/actuaria-lab.md, contratos docs/api/openapi.json, evidencia docs/verificacion-actuaria-lab.md, cuatro capturas reales y licencias. Los commits se agrupan por comportamiento funcional; la primera entrega frontend es una unidad mayor que la heurística de 400 líneas porque integra shell, contratos y ocho módulos dependientes, sin cortes artificiales que dejen imports rotos. Sin push, PR ni merge. Evaluación RDD nativa no disponible; no se inventó aprobación ni se cambió el interruptor.

L12. Commits locales: `eca4d31 feat(api): expose local scientific laboratory`; `43a13f9 feat(web): add interactive actuarial laboratories`. Verificación final propia: build repetido como spot check del verificador pasó; OpenAPI guardado coincide con app.openapi(); diff --check correcto. .gitattributes fija LF para sh y CRLF para cmd, comprobado por git check-attr. Scratch aislado verificado bajo TEMP y eliminado; no quedan servidores propios de las pruebas. Los cambios previos del usuario siguen sin incorporarse a estos commits.

L13. Cierre local: capacidades compatibles implementadas y evidencia disponible. Sin pasos ejecutables pendientes dentro del alcance autorizado: observador Gamma espera respuesta del usuario; conservador y resultados oficiales esperan al equipo; Linux y lector de pantalla no disponibles en esta sesión. No se presenta el conjunto como cierre científico final. Espejo Engram y resumen persistente no disponibles por ausencia de herramientas; registro local conservado.
