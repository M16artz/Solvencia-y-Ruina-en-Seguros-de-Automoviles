import { test, expect } from '@playwright/test';
import { mkdir } from 'node:fs/promises';

test('flujo científico real de extremo a extremo', async ({ page }) => {
  const errors: string[] = [];
  page.on('pageerror', (error) => errors.push(error.message));
  await page.goto('/laboratorio');
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Solvencia y riesgo de ruina');
  await expect(page.getByText('API conectada')).toBeVisible();
  await page.getByRole('navigation').getByRole('link', { name: '01 Random engine' }).click();
  await page.getByRole('button', { name: 'Generar secuencia', exact: true }).click();
  await expect(page.getByText('Uniforme obtenido')).toBeVisible();
  await page.getByRole('button', { name: 'Siguiente valor' }).click();
  await expect(page.getByText('Uniforme obtenido')).toBeVisible();
  await page.getByRole('navigation').getByRole('link', { name: '02 Probability models' }).click();
  await page.getByRole('button', { name: 'Generar muestras exponenciales' }).click();
  await expect(page.getByText('Tiempo T = −ln(U) / λ')).toBeVisible();
  await page.getByRole('button', { name: 'Siguiente transformación' }).click();
  await page.getByRole('button', { name: 'Gamma Severidad de reclamaciones' }).click();
  await page.getByRole('button', { name: 'Generar muestras Gamma' }).click();
  await expect(page.getByText('Eficiencia empírica', { exact: true })).toBeVisible();
  await page.getByRole('button', { name: 'Consultar trazado Gamma' }).click();
  await expect(page.getByRole('alert')).toContainText('Trazado Gamma pendiente');
  await page.getByRole('navigation').getByRole('link', { name: '03 Actuarial model' }).click();
  await page.getByRole('button', { name: 'Evaluar modelo', exact: true }).click();
  await expect(page.getByText('Tasa variable evaluada')).toBeVisible();
  await page.getByRole('button', { name: 'Generar balance con el motor' }).click();
  await expect(
    page.getByRole('figure', { name: 'Capital, entradas y salidas hasta T' }),
  ).toBeVisible();
  await page.getByRole('navigation').getByRole('link', { name: '04 Simulation engine' }).click();
  // Esperar la vista diferida: el módulo saliente también tiene un campo de capital.
  await expect(
    page.getByRole('button', { name: 'Generar trayectoria', exact: true }),
  ).toBeVisible();
  await page.getByRole('spinbutton', { name: 'Capital inicial (USD)' }).fill('0');
  // Semilla verificada contra el motor: ruina previa y recuperación antes de T.
  await page.getByRole('spinbutton', { name: 'Semilla', exact: true }).fill('6');
  await expect(page.getByRole('spinbutton', { name: 'Capital inicial (USD)' })).toHaveValue('0');
  await expect(page.getByRole('spinbutton', { name: 'Semilla', exact: true })).toHaveValue('6');
  let simulations = 0;
  page.on('request', (r) => {
    if (r.url().includes('/simulation/compare')) {
      simulations++;
      expect(r.postDataJSON()).toEqual({ semilla: 6, capital: 0, politica: 'fija' });
    }
  });
  await page.getByRole('button', { name: 'Generar trayectoria' }).click();
  await expect(page.getByText('En pausa · Evento 1 /', { exact: false })).toBeVisible();
  await page.getByRole('button', { name: 'Siguiente evento', exact: true }).click();
  await expect(page.getByText('En pausa · Evento 2 /', { exact: false })).toBeVisible();
  await page.getByRole('button', { name: 'Evento anterior', exact: true }).click();
  await expect(page.getByText('En pausa · Evento 1 /', { exact: false })).toBeVisible();
  await page.getByRole('button', { name: 'Reproducir', exact: true }).click();
  await expect(page.getByRole('button', { name: 'Pausar', exact: true })).toBeVisible();
  await page.getByRole('button', { name: 'Pausar', exact: true }).click();
  await expect.poll(() => simulations).toBe(1);
  await page.getByRole('slider', { name: 'Línea temporal de eventos' }).press('End');
  await expect(page.getByText('Ruina histórica registrada')).toBeVisible();
  await page.getByRole('navigation').getByRole('link', { name: '05 Monte Carlo' }).click();
  await page.getByRole('spinbutton', { name: 'Réplicas por escenario' }).fill('10');
  const execution = page.waitForResponse(
    (r) => r.url().endsWith('/api/v1/monte-carlo/run') && r.request().method() === 'POST',
  );
  await page.getByRole('button', { name: 'Ejecutar experimento pequeño' }).click();
  const experiment = await (await execution).json();
  await expect(page.getByRole('heading', { name: 'Riesgo e incertidumbre' })).toBeVisible();
  await expect(
    page.getByText(`${experiment.resultados.barrido.resultados[0].cantidad_ruinas} / 10`, {
      exact: true,
    }),
  ).toBeVisible();
  await page.getByRole('navigation').getByRole('link', { name: '06 Risk analysis' }).click();
  await expect(
    page.getByRole('heading', { name: 'Probabilidad de ruina frente a capital' }),
  ).toBeVisible();
  await page.getByLabel('Escenario inspeccionado').selectOption('1');
  await page
    .getByRole('navigation')
    .getByRole('link', { name: '07 Scientific validation' })
    .click();
  await page.getByRole('button', { name: 'Ejecutar validaciones' }).click();
  await expect(page.getByRole('cell', { name: 'Chi-cuadrado', exact: true })).toHaveCount(1);
  await expect(page.getByRole('cell', { name: 'Chi-cuadrado', exact: true })).toBeVisible();
  await expect(page.getByRole('cell', { name: 'Kolmogorov-Smirnov', exact: true })).toBeVisible();
  expect(errors).toEqual([]);
});

test('modo científico protege parámetros y comunica oficial ausente', async ({ page }) => {
  await page.goto('/risk-analysis');
  await page.getByRole('combobox', { name: 'Modo de funcionamiento' }).selectOption('official');
  await expect(page.getByRole('alert')).toContainText('No hay resultados oficiales');
  await page.getByRole('navigation').getByRole('link', { name: '04 Simulation engine' }).click();
  await expect(page.getByRole('button', { name: 'Generar trayectoria' })).toBeDisabled();
  await expect(page.getByRole('spinbutton', { name: 'Capital inicial (USD)' })).toBeDisabled();
});

test('errores de conexión son explícitos', async ({ page }) => {
  await page.route('**/api/v1/health', (route) => route.abort());
  await page.goto('/laboratorio');
  await expect(page.getByRole('alert')).toContainText('No hay conexión con la API');
});

test('reflujo y capturas de módulos', async ({ page }) => {
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await mkdir('../docs/capturas', { recursive: true });
  for (const viewport of [
    { width: 1920, height: 1080 },
    { width: 1366, height: 768 },
    { width: 375, height: 812 },
    { width: 320, height: 780 },
  ]) {
    await page.setViewportSize(viewport);
    await page.goto('/laboratorio');
    await expect(page.getByRole('heading', { level: 1 })).toBeVisible();
    await expect(page.locator('path[data-from="Uniformes"][data-to="Exponencial"]')).toHaveCount(1);
    await expect(page.locator('path[data-from="Uniformes"][data-to="Gamma"]')).toHaveCount(1);
    await expect(
      page.locator('path[data-from="Exponencial"][data-to="Cramér–Lundberg"]'),
    ).toHaveCount(1);
    await expect(page.locator('path[data-from="Gamma"][data-to="Cramér–Lundberg"]')).toHaveCount(1);
    expect(
      await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth),
    ).toBe(true);
    if (viewport.width >= 1366)
      await page.screenshot({
        path: `../docs/capturas/overview-${viewport.width}.png`,
        fullPage: true,
      });
  }
  await page.setViewportSize({ width: 1366, height: 768 });
  await page.goto('/simulation-engine');
  await page.getByRole('button', { name: 'Generar trayectoria' }).click();
  await page.getByRole('slider', { name: 'Línea temporal de eventos' }).press('End');
  await expect(page.locator('.scatterlayer .trace')).toHaveCount(2);
  await page.locator('h1').scrollIntoViewIfNeeded();
  await page.screenshot({ path: '../docs/capturas/simulation-1366.png', fullPage: true });
  await page.goto('/risk-analysis');
  const result = await page.request.post('/api/v1/monte-carlo/run', {
    data: { replicas: 20, capitales: [0, 20000, 40000, 60000, 80000, 100000] },
  });
  expect(result.ok()).toBe(true);
  const experiment = await result.json();
  await page.reload();
  await page.getByRole('combobox', { name: 'Experimento visible' }).selectOption(experiment.id);
  await expect(
    page.getByRole('heading', { name: 'Probabilidad de ruina frente a capital' }),
  ).toBeVisible();
  await expect(page.locator('.scatterlayer .trace')).toHaveCount(2);
  await page.locator('h1').scrollIntoViewIfNeeded();
  await page.screenshot({ path: '../docs/capturas/risk-1366.png', fullPage: true });
});

test('la aplicación y la documentación no necesitan servicios de Internet', async ({ page }) => {
  const external: string[] = [];
  await page.route('**/*', (route) => {
    const url = new URL(route.request().url());
    if (!['127.0.0.1', 'localhost'].includes(url.hostname)) {
      external.push(url.origin);
      return route.abort();
    }
    return route.continue();
  });
  await page.goto('/probability-models');
  await page.getByRole('button', { name: 'Generar muestras exponenciales' }).click();
  await expect(page.locator('.scatterlayer .trace')).toHaveCount(3);
  await page.goto('http://127.0.0.1:8000/docs');
  await expect(page.getByText('POST /api/v1/random/sequence', { exact: false })).toBeVisible();
  expect(external).toEqual([]);
});

test('movimiento reducido y navegación de presentación', async ({ page }) => {
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await page.goto('/simulation-engine');
  await page.getByRole('button', { name: 'Generar trayectoria' }).click();
  await expect(page.getByRole('button', { name: 'Reproducir', exact: true })).toBeDisabled();
  await page.getByRole('button', { name: 'Siguiente evento' }).click();
  await expect(page.getByText('En pausa · Evento 2 /', { exact: false })).toBeVisible();
  await page.getByRole('button', { name: 'Presentación', exact: true }).click();
  await expect(page.locator('.app-shell')).toHaveClass(/presentation/);
  await page.locator('h1').click();
  await page.keyboard.press('ArrowRight');
  await expect(page).toHaveURL(/monte-carlo/);
});
