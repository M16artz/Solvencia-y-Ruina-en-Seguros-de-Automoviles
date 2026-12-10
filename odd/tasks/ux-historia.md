# UX historia guiada

Implement the approved `design/app-historia/` mockups in the real React front (`frontend/`), with every number computed by the Python engine through the API.
Branch `feature/ux-historia` (from `origin/feature/aplicacion-presentacion`). Alejandro owns the code; Miguel reviews.

## Specs

- S1. The app is a 4-step guided story: "Un futuro posible", "500 futuros", "¿Cuánto capital?", "¿Fija o variable?", as in `design/app-historia/01..04`. "no veamos teoria aca, la teoria la damos en las diapos": no formulas, generators or validation tests on these screens.
- S2. Typography Atkinson Hyperlegible Next, generous spacing, nothing crowded: "con otra tipografia, mas espacio por que parece todo amontonado".
- S3. Steps 3 and 4 are live simulations with charts that show the why: "la idea seria simular dee verdad algo, mostrar grafico, mostrar el por que".
- S4. Capital is typed: "poder tipear mejor, con lo mismo de dinero, pero tipear" (range $0–$110.000, Spanish error messages).
- S5. No modals or overlays covering the scene: "para que mne sirve ver anterior o siguiente si el modal lo tapa. no le veo sentido", "sigo sin ver el boton para salir del modal". Playback bar always visible under the scene, with ordered hierarchy: "ordenaro los botones darle jerarquia", including step back: "no hay boton para volver".
- S6. Every screen shows the scenario it simulates: "abria que todas las pantallas mostrar con que data se simula, porque asi queda muy a adivinar eso" — only the editable scenario band: "quita esta seccion, solo maten lo del escenario".
- S7. Scenario edits are saved with an explicit button: "no hay boton para guardar", "mas bein seria un guardar cambios" (label "Guardar cambios"; "✓ Guardado" when nothing is pending).
- S8. Step 2 uses the full width ("hay espacio sin usar a la derecha") with the live "¿Cuándo quiebran?" chart.
- S9. Crash scene driven by the engine's real claim events: "agregar alguna simulacion grafica de choques de carros y que tengan impacto directo con los resultados".
- S10. Project rule (docs/actuaria-lab.md): the web does not implement LCG, samplers, simulation, estimators, intervals or optimal capitals; numbers come from the engine via the API.

## Tasks

| ID | Specs | Route | Status | Commit |
|---|---|---|---|---|
| T1 | S10 | explore: map API vs screens, API gaps | done (L5) | — |
| T2 | S9, S10 | API: `/historia/barrido` + `/historia/futuros` per L6 contract (+ pytest, OpenAPI, client) | pending | — |
| T3 | S1, S2, S5, S6, S7, S4 | front shell: story routes, stepper, font, scenario band, playback bar, URL state; old lab under `/laboratorio` | pending | — |
| T4 | S1, S9 | screen 1 Un futuro posible | pending | — |
| T5 | S1, S8 | screen 2 500 futuros | pending | — |
| T6 | S3 | screen 3 ¿Cuánto capital? live sweep + fan | pending | — |
| T7 | S3 | screen 4 ¿Fija o variable? | pending | — |
| T8 | all | tests (vitest, e2e, pytest), lint, build, docs | pending | — |

## Log

- L1 (user, verbatim): "a ver vamos asi nos repartimos, yo me encargo primero del front con la base ya existente, mis comapañeros actualizan el doc, y cuando ya este listo, te lo pasoa ctualizamos formulas matematicas y scamos los resultados. primero como me planteas para mejorar la ux de esto. ademas quiero agregar alguna simulacion grafica de choques de carros y que tengan impacto directo con los resultados, si se puede claro"
- L2 (user): chose option 2 (historia guiada) with new typography, more space and justified sections; no theory in the app.
- L3 (user): canvas comments applied to design/app-historia (typed capital, playback hierarchy, step back, no modals, scenario band, Guardar cambios, step 2 full width). Comments resolved: qgdwvgnw, meblew0j, j3v8kdbe, jq94q9ws, 6w54vsei, zdd7bcs6, yjckti3u, 8ced19zt, rfz2yy05, swgu0f08, ulrllx1a.
- L4 (user, verbatim): "y con ese cambio ya implemente, tambien no se si pudeas generarme un link de cloudflare apra que mis compañeros vean mas facil"
- L5 (explore evidence): `/simulation/trajectory` uses `LCG(semilla)` directly (laboratorio.py ~96-102) while `barrer_capital` uses `crear_subflujo(semilla_base, idx_capital, replica, PresupuestoSemillas(len(capitales), N, 1000))` (barrido.py ~158-160, semillas.py ~100-113); fija/variable share streams (CRN). Monte Carlo keeps only `capitales_finales` per replica (no per-replica ruin/time, no trajectories, `total_primas` dropped). `MonteCarloSolicitud` caps 12 capitals and capitals×replicas ≤ 3000. Pilot speed ≈ 0.32 ms/replica → 12×500×2 ≈ 4 s. `_cpu` semaphore allows one experiment at a time.
- L6 (parent decisions, technical): new HTTP-only endpoints in `aplicacion/laboratorio.py` + `presentacion/api/esquemas.py` + `app.py`, no change to engine algorithms, `barrido.py`, `resultado.py` or existing endpoints/limits.
  - Fixed story grid: capitals 0..110000 step 10000 (12), N = 500, horizon/params from `config/dev.json`, seed from request (default 12345). Streams exactly as `barrer_capital`: `crear_subflujo(semilla, idx_capital, replica, PresupuestoSemillas(12, 500, UNIFORMES_POR_REPLICA))`.
  - Off-grid typed capital (S4): use the stream of the nearest lower grid capital (idx = floor(capital/10000), clamped 0..11) with the typed capital as initial reserve; the API reports which grid futures were used.
  - `POST /historia/barrido {semilla}` → for each grid capital × política: ψ, Wilson IC, ruinas, and per replica `ruina` (bool), `tiempo_ruina` (null if none), `capital_final`, `prima_media_anual` (= total_primas / horizonte); plus u* per política using the existing barrido criterion (ψ ≤ umbral, point estimate). A pytest must prove ψ, ruinas and u* equal `barrer_capital` on the same grid/N/seed. Deterministic → cache results in memory per (semilla) for the story; respect the `_cpu` semaphore.
  - `POST /historia/futuros {semilla, capital, politicas[1..2], replicas[1..100]}` → per replica × política: events (tiempo, tipo siniestro/cambio_anio, monto, reserva_anterior, reserva, tasa_aplicada), `tiempo_ruina`, `capital_final`, and premium per year. Same streams as above, so replica k matches replica k in `/historia/barrido` (pytest proves ruin flag/time/capital_final equality for a sample of replicas). Reuse the existing event-building helper of `trayectoria` (extract, don't duplicate).
  - Front: story is the main app at `/` (`/` = paso 1, `/500-futuros`, `/cuanto-capital`, `/fija-o-variable`); the existing ACTUARIA LAB modules move under `/laboratorio/...` reachable from a small footer link (kept for technical questions; not deleted). The web derives only display aggregates (e.g. cumulative ruins by time from per-replica `tiempo_ruina`); no simulation in the browser. Rendering ported from `design/app-historia/*.html` (SVG road, tickets, tank, mosaic, fans, bars, premium chart); the mockup JS engine is NOT ported.
  - Font: `@fontsource/atkinson-hyperlegible-next` (or the closest Fontsource package available) bundled locally like the existing fonts.
