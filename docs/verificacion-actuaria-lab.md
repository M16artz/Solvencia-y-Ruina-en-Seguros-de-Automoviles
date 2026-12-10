# Verificación de ACTUARIA LAB

Estado: versión funcional local verificada. Las limitaciones científicas y de plataforma se mantienen explícitas.

## Resultado final

| Comprobación | Resultado observado |
|---|---|
| Suite Python completa, repositorio real con .git | **294 passed**, 1 advertencia, 102,81 s |
| Vitest | **7 passed**, 2 archivos, 1,74 s |
| TypeScript strict | Correcto, sin errores |
| ESLint | Correcto, sin errores |
| Build Vite final | Correcto; advertencia de tamaño de Plotly diferido |
| Playwright, barrido inicial independiente de 6 escenarios | **5 passed, 1 failed** por sincronización de entrada del recorrido completo |
| Playwright, recheck final acotado a recorrido y mapa/capturas | **2 passed**, 22,7 s; salida 0, mismo fallo corregido sin reducir la comprobación de ruina |
| Instalación editable `pip install -e . --no-deps` | Correcta |
| Dependencias npm directas | Árbol instalado consistente, sin dependencias inválidas |
| Arranque de presentación Windows en copia aislada | `/`, `/simulation-engine`, `/docs` y health responden 200; interrupción devuelve 0 y cierra sus puertos |

El recheck fue dirigido a los dos escenarios afectados; **no se afirma una nueva ejecución completa de seis tests E2E**. Los otros cuatro escenarios (modo científico, conexión fallida, movimiento reducido y documentación sin servicios de Internet) ya pasaron en el barrido independiente. No quedan fallos candidatos conocidos de esas comprobaciones.

La suite en copia aislada sin `.git` había dado 292 verdes y un fallo existente que exige metadatos Git reales. La ejecución final de 294 pruebas en el repositorio real resolvió esa carencia de evidencia; no se alteró ni omitió la prueba.

## Evidencia inicial

- Git: `feature/aplicacion-presentacion`; HEAD, develop y origin/develop = `152bb6356352e01469fb7cada22d49592fc8e621`. Fetch actualizado; sin merges, push ni PR. Cambios previos conservados.
- Suite Python inicial: **265 passed in 104.49s**, ninguna omitida. Python global no tenía pytest; se usó `.venv` existente.
- Primer conjunto de endpoints: **23 passed in 7.17s**, una advertencia de deprecación upstream de Starlette al utilizar HTTPX. No se ocultó ni filtró.
- TypeScript strict, seis pruebas Vitest y ESLint pasaron antes de las últimas mejoras de contratos/documentación. Build Vite pasó; advertencia de tamaño del módulo Plotly diferido.
- Recorrido E2E real: **1 passed in 12.4s** después de corregir los selectores de prueba y utilizar una semilla con ruina verificada. Sin excepciones de página en ese recorrido.

## Incidencias corregidas

- La consulta de experimentos retenía IDs bajo el lock y luego volvía a buscarlos; una expulsión concurrente podía producir 404 en toda la colección. Se copian los resúmenes completos dentro del lock. La prueba pública determinista observó **RED: 404** y **GREEN: 200 con los doce IDs originales**.
- El recorrido E2E podía rellenar un control de capital del módulo saliente durante la navegación diferida. Se espera el botón único de la nueva vista, se verifican los campos `0` y `6`, se comprueba el cuerpo HTTP exacto y se conserva la exigencia de ruina histórica. El recheck independiente pasó.
- El SVG del sistema conectaba incorrectamente exponencial con Gamma. Ahora Uniformes se bifurca a ambas distribuciones y ambas alimentan Cramér–Lundberg; la fuente y las capturas se comprobaron.

- `fixed` coincidía con la utilidad de posición de Tailwind. Los roles científicos usan ahora `policy-fixed` y `tone-fixed`, evitando superposiciones.
- Plotly eliminaba gráficas al resolver una limpieza asíncrona de StrictMode. La instancia se carga una vez, la limpieza es síncrona si la librería ya está cargada y las actualizaciones usan `react` sin purgar por fotograma. Las capturas esperan trazas SVG renderizadas, no solo la existencia del contenedor.
- El consumidor de caché sin queryFn generaba avisos de TanStack Query; se utiliza `skipToken`.
- El test asumía ruina con semilla 12345 y capital cero. El motor no la producía. Se verificó semilla 6: primera ruina `3.089422067742038` años, reserva final `27510.491806140482` USD. Se usa como caso reproducible de recuperación posterior.
- TypeScript 7 no era compatible con openapi-typescript y typescript-eslint instalados. Se fijó 5.9.3 sin forzar peers. ESLint 9 fue sustituido por 10 soportado, tras comprobar compatibilidad de plugins. Plotly utiliza sus tipos nativos; se retiró el paquete @types duplicado.
- La terminación de procesos de Playwright en Windows restringido quedó bloqueada por el sandbox. La ejecución con permiso terminó correctamente. No se terminaron procesos ajenos.

## Capturas

Generadas por Playwright, con datos reales y escala 1366×768/1920×1080, sin recursos de terceros:

- [Sistema 1366](capturas/overview-1366.png)
- [Sistema 1920](capturas/overview-1920.png)
- [Simulación](capturas/simulation-1366.png)
- [Riesgo](capturas/risk-1366.png)

La prueba de reflujo comprueba 320, 375, 1366 y 1920 px de ancho. Se comprueba navegación de presentación con movimiento reducido y protección de parámetros en modo científico. No se ha probado una matriz de navegadores, lectores de pantalla reales ni Linux: no se declara conformidad WCAG global o validación multiplataforma.

## Pendientes externos

La traza individual Gamma necesita autorización de instrumentación; el endpoint devuelve 501. El capital conservador y resultados oficiales finales dependen del trabajo científico del equipo. Las bandas de convergencia no existen en el contrato actual. La imagen de referencia no estuvo disponible como adjunto accesible.

Engram, su espejo de tareas y la evaluación nativa de gentle-ai no estuvieron disponibles. Se conserva el seguimiento en `odd/tasks/actuaria-lab.md`; no se simulan memoria persistida ni aprobaciones.

## Entrega local

- `eca4d31` — `feat(api): expose local scientific laboratory`.
- `43a13f9` — `feat(web): add interactive actuarial laboratories`.
- Evidencia y capturas en el commit `docs(lab): record verification and scientific limitations`.

No se hizo push, merge remoto ni PR. La rama sigue siendo `feature/aplicacion-presentacion`; las modificaciones previas de Ola 5 y guías del usuario permanecen fuera de estos commits. Los scripts llevan atributos Git de fin de línea específicos (sh LF, cmd CRLF). El contrato OpenAPI guardado coincide con `app.openapi()`. El scratch de verificación fue eliminado tras comprobar que su ruta resuelta estaba bajo TEMP y correspondía exactamente al directorio creado por el verificador.
