import AxeBuilder from '@axe-core/playwright';
import { Page, Route, expect, test } from '@playwright/test';
import { FakeGamification, ORIGIN, mockPlatform } from './support/mock-platform';

/**
 * Onboarding de perfil (auditoría learner-profile, Ciclos 0–3): consentimiento, edad mínima, diagnóstico
 * accesible con teclado y cierre. learner-profile se simula con estado sobre los contratos 1.1.
 */
interface ProfileFake {
  status: 'missing' | 'draft' | 'diagnosed';
  consents: string[];
  answers: unknown[] | null;
}

const SCENARIOS = [1, 2, 3].map((n) => ({
  id: `s${n}`,
  order_index: n,
  title: `Escenario ${n}`,
  description: `¿Cómo prefieres avanzar en el paso ${n}?`,
  option_a: `Leer la teoría ${n}`,
  option_b: `Practicar ${n}`,
  option_c: `Ver un ejemplo ${n}`,
}));

function reply(route: Route, body: unknown, status = 200) {
  return route.fulfill({
    status,
    contentType: 'application/json',
    headers: { 'Access-Control-Allow-Origin': ORIGIN, 'Access-Control-Allow-Credentials': 'true' },
    body: JSON.stringify(body),
  });
}

function profile(fake: ProfileFake) {
  return {
    schema_version: '1.1.0', profile_id: 'p-1', user_ref: 'e2e-ana', target_topic: 'SQL', learning_goals: ['Reportes'],
    age_band: 'adult', prior_knowledge_level: 'beginner', experience_summary: null, interests: [], motivations: [],
    preferred_modalities: ['interactive'], pace: 'moderate', language: 'es', status: fake.status,
    cognitive_profile: { learning_style: 'mixed', analytical_vs_practical: 'balanced', attention_span_minutes: 20,
      preferred_complexity: 'step_by_step', notes: null },
    updated_at: '2026-12-05T00:00:00Z',
  };
}

async function mockProfileService(page: Page, fake: ProfileFake) {
  await mockPlatform(page, new FakeGamification());
  // Registrado después de mockPlatform: tiene prioridad para las rutas de learner-profile.
  await page.route(/http:\/\/localhost:8001\/.*/, async (route) => {
    const req = route.request();
    const path = new URL(req.url()).pathname;
    if (req.method() === 'OPTIONS') return route.fallback();
    if (path === '/api/v1/privacy/notice') {
      return reply(route, {
        policy_version: '2026.12.2', controller: 'KronLearn', contact_email: null, rights: [],
        purposes: [
          { id: 'educational_profiling', title: 'Perfilamiento educativo', description: 'Personaliza tu ruta.', legal_basis: 'consent', required: true },
          { id: 'ai_external_processing', title: 'IA externa', description: 'Sin datos que te identifiquen.', legal_basis: 'consent', required: false },
          { id: 'affective_coaching', title: 'Acompañamiento emocional', description: 'Detecta estrés.', legal_basis: 'explicit_consent', required: false },
        ],
      });
    }
    if (path === '/api/v1/privacy/consents' && req.method() === 'POST') {
      fake.consents.push(req.postDataJSON().purpose);
      return reply(route, { id: 'c', status: 'granted' }, 201);
    }
    if (path === '/api/v1/profile/me') {
      return fake.status === 'missing' ? reply(route, { detail: { code: 'profile_not_found' } }, 404) : reply(route, profile(fake));
    }
    if (path === '/api/v1/profile/init' && req.method() === 'POST') {
      if (!fake.consents.includes('educational_profiling')) return reply(route, { detail: { code: 'consent_required' } }, 403);
      if (req.postDataJSON().age < 14) return reply(route, { detail: { code: 'minimum_age' } }, 403);
      fake.status = 'draft';
      return reply(route, { learner_profile: profile(fake), scenarios: SCENARIOS }, 201);
    }
    if (path === '/api/v1/profile/me/diagnostic') return reply(route, { status: fake.status, scenarios: SCENARIOS });
    if (path === '/api/v1/profile/answers' && req.method() === 'POST') {
      fake.answers = req.postDataJSON().answers;
      fake.status = 'diagnosed';
      return reply(route, {
        learner_profile: profile(fake),
        diagnostic_summary: 'Tu ruta de SQL se adaptará a un enfoque practical.',
        recommended_starting_focus: ['Empezar con ejercicios y un mini-proyecto guiado'],
      });
    }
    return route.fallback();
  });
}

test.describe('Onboarding de perfil', () => {
  test('consentimiento, edad mínima, diagnóstico con teclado y cierre', async ({ page }) => {
    const fake: ProfileFake = { status: 'missing', consents: [], answers: null };
    await mockProfileService(page, fake);
    await page.goto('/profile/init');

    await page.getByLabel('¿Qué quieres aprender?').fill('SQL');
    await page.getByLabel('Edad').fill('12');
    await page.getByRole('button', { name: 'Continuar al diagnóstico' }).click();
    await expect(page.getByText('Este consentimiento es necesario')).toBeVisible();
    expect(fake.consents).toEqual([]);

    await page.getByRole('checkbox', { name: /Perfilamiento educativo/ }).check();
    await page.getByRole('button', { name: 'Continuar al diagnóstico' }).click();
    await expect(page.getByRole('alert')).toContainText('14 años');

    await page.getByLabel('Edad').fill('30');
    await page.getByRole('button', { name: 'Continuar al diagnóstico' }).click();
    await expect(page).toHaveURL(/\/profile\/detect$/);
    expect(fake.consents).toContain('educational_profiling');
    expect(fake.consents).not.toContain('affective_coaching');

    for (let n = 1; n <= 3; n++) {
      await expect(page.getByRole('progressbar')).toHaveAttribute('aria-valuetext', `Pregunta ${n} de 3`);
      const option = page.getByRole('radio', { name: `Practicar ${n}` });
      await option.focus();
      await page.keyboard.press('Space');
      await expect(option).toBeChecked();
      await page.getByRole('button', { name: n === 3 ? 'Ver mi perfil' : 'Siguiente' }).click();
    }

    await expect(page).toHaveURL(/\/profile\/finalize$/);
    await expect(page.getByText('enfoque practical')).toBeVisible();
    expect(fake.answers).toHaveLength(3);
    expect(await page.evaluate(() => localStorage.getItem('profile'))).toBeNull();
  });

  test('un diagnóstico interrumpido se retoma al volver', async ({ page }) => {
    await mockProfileService(page, { status: 'draft', consents: ['educational_profiling'], answers: null });
    await page.goto('/profile/init');
    await expect(page).toHaveURL(/\/profile\/detect$/);
    await expect(page.getByRole('radio')).toHaveCount(3);
  });

  for (const path of ['/profile/init', '/profile/detect']) {
    test(`axe sin violaciones serias · ${path}`, async ({ page }) => {
      await mockProfileService(page, { status: path.endsWith('init') ? 'missing' : 'draft', consents: [], answers: null });
      await page.goto(path);
      await page.waitForSelector(path.endsWith('init') ? 'form' : 'input[type="radio"]');
      const result = await new AxeBuilder({ page }).include('main').withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']).analyze();
      const serious = result.violations.filter((v) => v.impact === 'serious' || v.impact === 'critical').map((v) => v.id);
      expect(serious).toEqual([]);
    });
  }
});
