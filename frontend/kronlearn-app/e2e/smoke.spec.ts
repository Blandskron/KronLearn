import { test, expect } from '@playwright/test';

test.describe('KronLearn Smoke E2E', () => {
  test('carga portal público de verificación sin sesión', async ({ page }) => {
    await page.goto('/verify');
    await expect(
      page.getByRole('heading', { name: 'Verificación Pública de Certificados', level: 3 })
    ).toBeVisible();
  });

  test('redirige /admin sin sesión hacia /login o /forbidden', async ({ page }) => {
    await page.goto('/admin');
    await expect(page).toHaveURL(/\/(login|forbidden)/);
  });

  test('pantalla de login carga correctamente con botón de KronIAM', async ({ page }) => {
    await page.goto('/login');
    await expect(page.getByRole('button', { name: /Entrar con KronIAM/i })).toBeVisible();
  });
});
