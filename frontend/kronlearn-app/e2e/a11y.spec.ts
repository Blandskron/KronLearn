import AxeBuilder from '@axe-core/playwright';
import { expect, test } from '@playwright/test';
import { FakeGamification, mockPlatform } from './support/mock-platform';

/**
 * Accesibilidad (WCAG 2.2 AA) y responsive de las pantallas de gamificación y privacidad, en tema claro
 * y oscuro. Falla ante violaciones serias o críticas de axe y ante scroll horizontal.
 */
const PAGES = [
  { name: 'Mi progreso', path: '/gamification/points', tab: null, ready: '.history, .level__value' },
  { name: 'Leaderboard global', path: '/gamification/ranking', tab: null, ready: 'table' },
  { name: 'Liga semanal', path: '/gamification/ranking', tab: 'Liga semanal', ready: 'table' },
  { name: 'Privacidad', path: '/settings/privacy', tab: null, ready: 'input[role="switch"]' },
] as const;
const VIEWPORTS = [
  { width: 360, height: 740 },
  { width: 1280, height: 800 },
];

for (const theme of ['light', 'dark'] as const) {
  for (const p of PAGES) {
    test(`axe · ${p.name} · ${theme}`, async ({ page }) => {
      await page.addInitScript((t) => localStorage.setItem('kronlearn.theme', t), theme);
      await mockPlatform(page, new FakeGamification());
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
    await mockPlatform(page, new FakeGamification());
    for (const p of PAGES) {
      await page.goto(p.path);
      await page.waitForSelector(p.ready, { timeout: 10_000 });
      const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
      expect(overflow, p.name).toBeLessThanOrEqual(0);
    }
  });
}
