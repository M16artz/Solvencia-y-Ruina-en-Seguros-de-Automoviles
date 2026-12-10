import { test, expect } from '@playwright/test';

test('la historia guiada recorre los cuatro pasos con datos del motor', async ({ page }) => {
  const errors: string[] = [];
  page.on('pageerror', (error) => errors.push(error.message));
  await page.goto('/');
  await expect(page.getByRole('heading', { level: 1 })).toHaveText(
    '¿Qué le pasa a la caja en cinco años de choques?',
  );
  // La barra se habilita cuando llegan los eventos del motor.
  await expect(page.getByRole('button', { name: 'Siguiente choque' })).toBeEnabled();
  for (const [link, path] of [
    ['Siguiente: 500 futuros', '/500-futuros'],
    ['Siguiente: ¿Cuánto capital?', '/cuanto-capital'],
    ['Siguiente: ¿Fija o variable?', '/fija-o-variable'],
  ]) {
    await page.getByRole('link', { name: link }).click();
    await expect(page).toHaveURL(new RegExp(`${path}\\?prima=fija&capital=20000$`));
    // El barrido del motor tarda unos segundos la primera vez.
    await expect(page.getByRole('button', { name: 'Ver el final ⏭' })).toBeEnabled({
      timeout: 30000,
    });
    await expect(page.getByRole('alert')).toHaveCount(0);
  }
  expect(errors).toEqual([]);
});
