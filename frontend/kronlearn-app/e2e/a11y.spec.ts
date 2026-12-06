import AxeBuilder from '@axe-core/playwright';
import { expect, test } from '@playwright/test';
import { FakeGamification, FakeNotifications, mockPlatform } from './support/mock-platform';

/**
 * Accesibilidad (WCAG 2.2 AA) y responsive de las pantallas de gamificación, privacidad y notificaciones,
 * en tema claro y oscuro. Falla ante violaciones serias o críticas de axe y ante scroll horizontal.
 */
const PAGES = [
  { name: 'Mi progreso', path: '/gamification/points', tab: null, ready: '.history, .level__value' },
  { name: 'Leaderboard global', path: '/gamification/ranking', tab: null, ready: 'table' },
  { name: 'Liga semanal', path: '/gamification/ranking', tab: 'Liga semanal', ready: 'table' },
  { name: 'Privacidad', path: '/settings/privacy', tab: null, ready: 'input[role="switch"]' },
  { name: 'Notificaciones', path: '/notifications/inbox', tab: null, ready: '#inbox-panel .item' },
  { name: 'Notificaciones no leídas', path: '/notifications/inbox', tab: 'No leídas', ready: '#inbox-panel .item' },
] as const;

/** Avisos de muestra: retos, rango y racha, leídos y no leídos, de hoy y de días anteriores. */
function sampleNotifications(): FakeNotifications {
  const fake = new FakeNotifications();
  fake.add('streak_lost', 'Tu racha de 5 días terminó. Hoy empezaste una nueva.', { previous_streak: 5 }, 3 * 24 * 60);
  fake.add('challenge_status', 'Aceptaron tu reto sobre «Redes».', { challenge_id: 'c1', status: 'accepted' }, 26 * 60).is_read = true;
  fake.add('badge_awarded', '¡Alcanzaste el rango Practicante!', { badge_code: 'BADGE-TIER-2-PRACTICANTE' }, 30);
  fake.add('challenge_received', 'Te retaron a un duelo sobre «Python».', { challenge_id: 'c2' }, 5);
  return fake;
}
const VIEWPORTS = [
  { width: 360, height: 740 },
  { width: 1280, height: 800 },
];

for (const theme of ['light', 'dark'] as const) {
  for (const p of PAGES) {
    test(`axe · ${p.name} · ${theme}`, async ({ page }) => {
      await page.addInitScript((t) => localStorage.setItem('kronlearn.theme', t), theme);
      await mockPlatform(page, new FakeGamification(), { notifications: sampleNotifications() });
      await page.goto(p.path);
      if (p.tab) await page.getByRole('tab', { name: p.tab }).click();
      await page.waitForSelector(p.ready, { timeout: 10_000 });

      const result = await new AxeBuilder({ page })
        .include('#main-content')
        .withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa'])
        .analyze();
      const serious = result.violations
        .filter((v) => v.impact === 'serious' || v.impact === 'critical')
        .map((v) => `${v.id}: ${v.nodes.map((n) => n.target.join(' ')).join(', ')}`);
      expect(serious).toEqual([]);
    });
  }
}

for (const viewport of VIEWPORTS) {
  test(`sin scroll horizontal · ${viewport.width}px`, async ({ page }) => {
    await page.setViewportSize(viewport);
    await mockPlatform(page, new FakeGamification(), { notifications: sampleNotifications() });
    for (const p of PAGES) {
      await page.goto(p.path);
      await page.waitForSelector(p.ready, { timeout: 10_000 });
      const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
      expect(overflow, p.name).toBeLessThanOrEqual(0);
    }
  });
}

for (const theme of ['light', 'dark'] as const) {
  test(`axe · panel de notificaciones abierto · ${theme}`, async ({ page }) => {
    await page.addInitScript((t) => localStorage.setItem('kronlearn.theme', t), theme);
    await mockPlatform(page, new FakeGamification(), { notifications: sampleNotifications() });
    await page.goto('/gamification/points');
    await page.getByRole('button', { name: /^Notificaciones, \d+ sin leer$/ }).click();
    await page.getByRole('dialog', { name: 'Notificaciones' }).locator('.item').first().waitFor();

    const result = await new AxeBuilder({ page })
      .include('[role="dialog"]')
      .withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa'])
      .analyze();
    const serious = result.violations
      .filter((v) => v.impact === 'serious' || v.impact === 'critical')
      .map((v) => `${v.id}: ${v.nodes.map((n) => n.target.join(' ')).join(', ')}`);
    expect(serious).toEqual([]);
  });
}
