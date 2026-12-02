import { test, expect } from '@playwright/test';

test.describe('KronLearn Smoke E2E', () => {
  test('carga portal público de verificación sin sesión', async ({ page }) => {
    await page.goto('/verify');
    await expect(page.getByText('Verificación Pública de Certificados')).toBeVisible();
  });

  test('redirige /admin sin sesión hacia /login o /forbidden', async ({ page }) => {
    await page.goto('/admin');
    await expect(page).toHaveURL(/\/(login|forbidden)/);
  });

  test('pantalla de login carga correctamente', async ({ page }) => {
    await page.goto('/login');
    await expect(page.locator('form')).toBeVisible();
  });
});
