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

  test('pantallas de acceso manual (/login y /register) muestran marca KronLearn sin exponer el proveedor interno', async ({ page }) => {
    await page.goto('/login?manual=1');
    await expect(page.getByRole('button', { name: /Iniciar sesión/i })).toBeVisible();
    await expect(page.getByText(/KronIAM/i)).toHaveCount(0);

    await page.goto('/register?manual=1');
    await expect(page.getByRole('button', { name: /Crear cuenta/i })).toBeVisible();
    await expect(page.getByText(/KronIAM/i)).toHaveCount(0);
  });
});
