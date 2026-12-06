import { expect, test } from '@playwright/test';
import { FakeGamification, FakeNotifications, mockPlatform } from './support/mock-platform';

/**
 * Notificaciones — Ciclo 3 de la auditoría: campana con el total real, panel accesible, marcado optimista
 * con reversión, bandeja con historial y llegada de avisos sin recargar.
 */
test.describe('Notificaciones — Ciclo 3', () => {
  const bell = (page: import('@playwright/test').Page) => page.getByRole('button', { name: /^Notificaciones/ });

  test('35 no leídas: la campana muestra 35 (no se queda en 20) y marcar una baja a 34 sin recargar', async ({ page }) => {
    const fake = new FakeNotifications().seed(35);
    await mockPlatform(page, new FakeGamification(), { notifications: fake });
    await page.goto('/gamification/points');

    await expect(bell(page)).toHaveAccessibleName('Notificaciones, 35 sin leer');
    await expect(bell(page)).toContainText('35');

    await bell(page).click();
    const dialog = page.getByRole('dialog', { name: 'Notificaciones' });
    await dialog.getByRole('button', { name: 'Marcar como leída: Aviso de prueba 35' }).click();
    await expect(bell(page)).toHaveAccessibleName('Notificaciones, 34 sin leer');
  });

  test('si el servicio falla al marcar, el contador vuelve y se avisa el error', async ({ page }) => {
    const fake = new FakeNotifications().seed(3);
    fake.failNextRead = true;
    await mockPlatform(page, new FakeGamification(), { notifications: fake });
    await page.goto('/gamification/points');

    await bell(page).click();
    await page.getByRole('dialog').getByRole('button', { name: /^Marcar como leída/ }).first().click();
    await expect(page.getByRole('alert')).toContainText('No pudimos marcar el aviso como leído');
    await expect(bell(page)).toHaveAccessibleName('Notificaciones, 3 sin leer');
  });

  test('el panel atrapa el foco y Escape lo devuelve a la campana', async ({ page }) => {
    await mockPlatform(page, new FakeGamification(), { notifications: new FakeNotifications().seed(2) });
    await page.goto('/gamification/points');

    await bell(page).click();
    const dialog = page.getByRole('dialog', { name: 'Notificaciones' });
    await expect(dialog.getByRole('button').first()).toBeFocused();
    for (let i = 0; i < 8; i++) {
      await page.keyboard.press('Tab');
      expect(await dialog.evaluate((el) => el.contains(document.activeElement))).toBe(true);
    }
    await page.keyboard.press('Escape');
    await expect(dialog).toBeHidden();
    await expect(bell(page)).toBeFocused();
  });

  test('"Marcar todas" deja la campana en 0 y la bandeja conserva el historial', async ({ page }) => {
    const fake = new FakeNotifications().seed(4);
    await mockPlatform(page, new FakeGamification(), { notifications: fake });
    await page.goto('/gamification/points');

    await bell(page).click();
    await page.getByRole('dialog').getByRole('button', { name: 'Marcar todas como leídas' }).click();
    await expect(bell(page)).toHaveAccessibleName('Notificaciones, ninguna sin leer');

    await page.getByRole('link', { name: 'Ver todas las notificaciones' }).click();
    await expect(page).toHaveURL(/\/notifications\/inbox$/);
    const panel = page.getByRole('tabpanel');
    await expect(panel.getByRole('listitem')).toHaveCount(4);
    await page.getByRole('tab', { name: 'No leídas' }).click();
    await expect(panel).toContainText('Estás al día');
  });

  test('un aviso de rango lleva a "Mi progreso" y queda leído', async ({ page }) => {
    const fake = new FakeNotifications();
    fake.add('badge_awarded', '¡Alcanzaste el rango Practicante!', { badge_code: 'BADGE-TIER-2-PRACTICANTE' });
    await mockPlatform(page, new FakeGamification(), { notifications: fake });
    await page.goto('/notifications/inbox');

    await page.getByRole('link', { name: 'Ver mi progreso: ¡Alcanzaste el rango Practicante!' }).click();
    await expect(page).toHaveURL(/\/gamification\/points$/);
    await expect(bell(page)).toHaveAccessibleName('Notificaciones, ninguna sin leer');
    await expect.poll(() => fake.items[0].is_read).toBe(true);
  });

  test('un aviso nuevo aparece en menos de un minuto sin recargar', async ({ page }) => {
    await page.clock.install();
    const fake = new FakeNotifications().seed(1);
    await mockPlatform(page, new FakeGamification(), { notifications: fake });
    await page.goto('/gamification/points');
    await expect(bell(page)).toHaveAccessibleName('Notificaciones, 1 sin leer');

    fake.add('challenge_received', 'Te retaron a un duelo sobre «Python».', { challenge_id: 'c9' });
    await page.clock.fastForward('01:01');
    await expect(bell(page)).toHaveAccessibleName('Notificaciones, 2 sin leer');
    await expect(page.locator('[aria-live="polite"]').filter({ hasText: 'Tienes 2 notificaciones sin leer' })).toHaveCount(1);
  });
});

test.describe('Notificaciones — Ciclo 4 (revisión de certificados)', () => {
  test('el estudiante ve la decisión del instructor y llega a sus certificados', async ({ page }) => {
    const fake = new FakeNotifications();
    fake.add('certificate_review_decided', 'El instructor pidió mejoras en «SQL certificable»: Repasa la lección 3', {
      review_id: 'r1',
      course_id: 'c1',
      course_title: 'SQL certificable',
      status: 'rejected',
    });
    await mockPlatform(page, new FakeGamification(), { notifications: fake });
    await page.goto('/notifications/inbox');

    const item = page.getByRole('tabpanel').getByRole('listitem').first();
    await expect(item).toContainText('Repasa la lección 3');
    await item.getByRole('link', { name: /^Ver mis certificados/ }).click();
    await expect(page).toHaveURL(/\/mis-certificaciones$/);
    await expect.poll(() => fake.items[0].is_read).toBe(true);
  });

  test('el aviso al instructor lleva a sus revisiones pendientes', async ({ page }) => {
    const fake = new FakeNotifications();
    fake.add('certificate_review_requested', 'Tienes un certificado por revisar en «SQL certificable».', {
      review_id: 'r1',
      catalog_course_id: 'cat-1',
      course_title: 'SQL certificable',
    });
    await mockPlatform(page, new FakeGamification(), { notifications: fake });
    await page.goto('/notifications/inbox');

    const link = page.getByRole('tabpanel').getByRole('link', { name: /^Revisar/ });
    await expect(link).toHaveAttribute('href', '/autoria/revisiones');
  });
});
