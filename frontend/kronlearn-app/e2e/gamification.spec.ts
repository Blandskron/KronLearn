import { expect, test } from '@playwright/test';
import { FakeGamification, mockPlatform } from './support/mock-platform';

test.describe('Gamificación — Ciclo 3', () => {
  test('aprobar un nivel → aviso "+N XP" → topbar al día sin recargar → Mi progreso muestra el movimiento', async ({ page }) => {
    const game = new FakeGamification();
    await mockPlatform(page, game);

    await page.goto('/cursos/niveles/lvl-1/preguntas');
    const xpLink = page.getByRole('link', { name: /XP\. Ver mi progreso/ }).first();
    await expect(xpLink).toHaveAccessibleName('4.980 XP. Ver mi progreso');

    await page.getByRole('radio', { name: '2', exact: true }).check();
    await page.getByRole('button', { name: 'Enviar respuestas' }).click();

    await expect(page.getByRole('status').filter({ hasText: '+50 XP' })).toContainText(
      '+50 XP · Nivel completado: Variables · ¡Nuevo rango: Practicante!'
    );
    await expect(xpLink).toHaveAccessibleName('5.030 XP. Ver mi progreso');

    // El resultado se muestra en un diálogo modal (Ciclo 4 de learning-paths): se cierra antes de seguir.
    await expect(page.getByRole('dialog', { name: 'Nivel aprobado' })).toBeVisible();
    await page.keyboard.press('Escape');
    await xpLink.click();
    await expect(page).toHaveURL(/\/gamification\/points$/);
    await expect(page.getByRole('heading', { level: 1, name: 'Mi progreso' })).toBeVisible();
    const history = page.getByRole('list', { name: /Movimientos de XP/ });
    await expect(history.getByRole('listitem').first()).toContainText('Nivel completado: Variables');
    await expect(history.getByRole('listitem').first()).toContainText('+50 XP');
    await expect(page.getByText('Practicante').first()).toBeVisible();
  });

  test('fuera del top 10 → el leaderboard muestra la fila "Tu posición"', async ({ page }) => {
    await mockPlatform(page, new FakeGamification(), { rankingOutsideTop: true });
    await page.goto('/gamification/ranking');

    const mine = page.locator('tr[aria-current="true"]');
    await expect(mine).toContainText('57');
    await expect(mine).toContainText('Tú');
    await expect(page.getByRole('table').getByRole('row')).toHaveCount(1 + 10 + 1); // cabecera + top + tu fila (el separador visual está oculto a tecnologías de apoyo)
  });

  test('gamificación caída → error con "Reintentar" (nunca 0) → servicio repuesto → reintento carga', async ({ page }) => {
    const game = new FakeGamification();
    game.down = true;
    await mockPlatform(page, game);
    await page.goto('/gamification/points');

    const levelCard = page.locator('.area-level');
    await expect(levelCard).toContainText('No pudimos cargar tu XP');
    await expect(levelCard).not.toContainText('0 XP');
    await expect(page.getByRole('link', { name: /XP no disponible/ }).first()).toBeVisible();

    game.down = false;
    await levelCard.getByRole('button', { name: 'Reintentar' }).click();
    await expect(levelCard).toContainText('4.980 XP');
  });

  test('leaderboard operable con teclado y podio con texto accesible', async ({ page }) => {
    await mockPlatform(page, new FakeGamification());
    await page.goto('/gamification/ranking');

    const global = page.getByRole('tab', { name: 'Global' });
    await expect(global).toHaveAttribute('aria-selected', 'true');
    await global.focus();
    await page.keyboard.press('ArrowRight');

    const league = page.getByRole('tab', { name: 'Liga semanal' });
    await expect(league).toBeFocused();
    await expect(league).toHaveAttribute('aria-selected', 'true');
    await expect(page.getByRole('tabpanel', { name: 'Liga semanal' })).toContainText('Puntaje de liga');

    await page.keyboard.press('ArrowLeft');
    await expect(global).toBeFocused();
    const firstRow = page.getByRole('table').getByRole('row').nth(1);
    await expect(firstRow).toContainText('Primer lugar');
  });
});

test.describe('Gamificación — Ciclo 4 (privacidad)', () => {
  test('ocultarse del leaderboard desde Privacidad → el leaderboard lo avisa y no muestra tu fila', async ({ page }) => {
    const game = new FakeGamification();
    await mockPlatform(page, game, { rankingOutsideTop: true });
    await page.goto('/settings/privacy');

    const toggle = page.getByRole('switch', { name: /Mostrar mi alias en el leaderboard/ });
    await expect(toggle).toBeChecked();
    await toggle.focus();
    await page.keyboard.press('Space');
    await expect(page.getByRole('status').filter({ hasText: 'Ya no apareces en el leaderboard.' })).toBeVisible();
    await expect(toggle).not.toBeChecked();
    expect(game.showInLeaderboard).toBe(false);

    await page.goto('/gamification/ranking');
    await expect(page.getByRole('note')).toContainText('Elegiste no aparecer');
    await expect(page.getByRole('table').getByRole('row')).toHaveCount(11);
    await expect(page.locator('tr[aria-current="true"]')).toHaveCount(0);

    await page.getByRole('note').getByRole('link', { name: 'Privacidad y Preferencias' }).click();
    await expect(page).toHaveURL(/\/settings\/privacy$/);
    await page.getByRole('switch', { name: /Mostrar mi alias/ }).check();
    await expect(page.getByRole('status').filter({ hasText: 'Tu alias vuelve a aparecer' })).toBeVisible();
    expect(game.showInLeaderboard).toBe(true);
  });
});

