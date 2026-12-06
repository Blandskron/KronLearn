import { Route, expect, test } from '@playwright/test';
import { FakeGamification, ORIGIN, mockPlatform } from './support/mock-platform';

/**
 * Auditoría learning-paths, Ciclos 0–3: el resultado de un nivel muestra solo datos del servidor y los
 * límites (enfriamiento entre intentos) se explican al estudiante.
 */
function reply(route: Route, body: unknown, status = 200, headers: Record<string, string> = {}) {
  return route.fulfill({
    status,
    contentType: 'application/json',
    headers: { 'Access-Control-Allow-Origin': ORIGIN, 'Access-Control-Allow-Credentials': 'true', ...headers },
    body: JSON.stringify(body),
  });
}

async function mockEvaluate(page: import('@playwright/test').Page, respond: (route: Route) => Promise<void>) {
  await mockPlatform(page, new FakeGamification());
  await page.route(/http:\/\/localhost:8003\/api\/v1\/levels\/evaluate$/, async (route) => {
    if (route.request().method() === 'OPTIONS') return route.fallback();
    return respond(route);
  });
}

test.describe('Evaluación de nivel honesta', () => {
  test('reprobar muestra el puntaje real y las preguntas a repasar, sin cifras inventadas', async ({ page }) => {
    await mockEvaluate(page, (route) =>
      reply(route, {
        level_id: 'lvl-1', course_id: 'c1', score: 0, threshold: 70, passed: false, course_completed: false,
        feedback: 'Obtuviste 0.0% (requerido: 70.0%). Repasa y vuelve a intentarlo.', certificate_code: null,
        certifiable: true,
        question_results: [{ question_id: 'q1', correct: false, explanation: 'La suma de dos enteros es otro entero.' }],
      })
    );
    await page.goto('/cursos/niveles/lvl-1/preguntas');
    await expect(page.getByRole('button', { name: /pista/i })).toHaveCount(0);

    await page.getByRole('radio', { name: '11', exact: true }).check();
    await page.getByRole('button', { name: 'Enviar respuestas' }).click();

    const dialog = page.getByRole('dialog', { name: 'Nivel no aprobado todavía' });
    await expect(dialog).toBeVisible();
    await expect(dialog).toContainText('0%');
    await expect(dialog).toContainText('de 70% requerido');
    await expect(dialog).toContainText('¿Qué imprime print(1 + 1)?');
    await expect(dialog).toContainText('La suma de dos enteros es otro entero.');
    await expect(dialog).not.toContainText(/promedio del grupo|asistencia|probabilidad|micro-actividades/);
    expect(await page.evaluate(() => localStorage.getItem('last_evaluation'))).toBeNull();

    await page.keyboard.press('Escape');
    await expect(dialog).toHaveCount(0);
  });

  test('el cuarto intento en una hora explica el enfriamiento', async ({ page }) => {
    await mockEvaluate(page, (route) =>
      reply(
        route,
        { detail: { code: 'attempt_cooldown', message: 'Ya usaste tus 3 intentos de esta hora para este nivel.' } },
        429,
        { 'Retry-After': '1800' }
      )
    );
    await page.goto('/cursos/niveles/lvl-1/preguntas');
    await page.getByRole('radio', { name: '2', exact: true }).check();
    await page.getByRole('button', { name: 'Enviar respuestas' }).click();
    await expect(page.getByText('Ya usaste tus 3 intentos de esta hora para este nivel.')).toBeVisible();
  });
});

test.describe('Cursos desde el contrato de learning-paths (Ciclo 1)', () => {
  test('Mis certificaciones abre el diploma por código y no ofrece diploma en cursos de práctica', async ({ page }) => {
    await mockPlatform(page, new FakeGamification());
    await page.route(/http:\/\/localhost:8003\/api\/v1\/levels\/me$/, (route) => {
      if (route.request().method() === 'OPTIONS') return route.fallback();
      const passed = [{ id: 'l1', order_index: 1, title: 'Nivel', passing_threshold: 70, state: 'passed', best_score: 100 }];
      return reply(route, [
        { schema_version: '1.0.0', course_id: 'c-cert', topic: 'SQL', title: 'SQL certificado', description: '', source: 'blueprint',
          certifiable: true, completed: true, completed_at: '2026-12-05T00:00:00Z', certificate_code: 'CERT-E2E-1', levels: passed },
        { schema_version: '1.0.0', course_id: 'c-prac', topic: 'SQL', title: 'SQL de práctica', description: '', source: 'authoring',
          certifiable: false, completed: true, completed_at: null, certificate_code: null, levels: passed },
      ]);
    });
    let requestedCompat = false;
    page.on('request', (req) => {
      if (req.url().includes('/certificaciones')) requestedCompat = true;
    });

    await page.goto('/mis-certificaciones');
    await expect(page.getByText('SQL certificado')).toBeVisible();
    await expect(page.getByText('Curso de práctica: sin certificado')).toBeVisible();
    await expect(page.getByRole('button', { name: /Ver Diploma/ })).toHaveCount(1);
    expect(requestedCompat).toBe(false);
  });
});

test.describe('Banco de preguntas real (Ciclo 3)', () => {
  test('un curso con solo preguntas de respaldo se explica como práctica y no ofrece diploma', async ({ page }) => {
    await mockPlatform(page, new FakeGamification());
    await page.route(/http:\/\/localhost:8003\/api\/v1\/levels\/me$/, (route) => {
      if (route.request().method() === 'OPTIONS') return route.fallback();
      const passed = [{ id: 'l1', order_index: 1, title: 'Nivel', passing_threshold: 70, state: 'passed', best_score: 100 }];
      return reply(route, [
        { schema_version: '1.0.0', course_id: 'c-tpl', topic: 'SQL', title: 'SQL de respaldo', description: '', source: 'blueprint',
          question_source: 'template', certifiable: false, completed: true, completed_at: null, certificate_code: null, levels: passed },
      ]);
    });

    await page.goto('/mis-certificaciones');
    await expect(page.getByText('SQL de respaldo')).toBeVisible();
    await expect(page.getByText('Preguntas de respaldo: curso de práctica sin certificado')).toBeVisible();
    await expect(page.getByRole('button', { name: /Ver Diploma/ })).toHaveCount(0);
  });

  test('la antigua página suelta "Generar Nivel" lleva a Mis cursos y no llama a evaluation', async ({ page }) => {
    await mockPlatform(page, new FakeGamification());
    let calledGenerate = false;
    page.on('request', (req) => {
      if (req.url().includes('/generate-level') && req.url().includes('8006')) calledGenerate = true;
    });

    await page.goto('/evaluation/generate-level');
    await expect(page).toHaveURL(/\/cursos\/list$/);
    expect(calledGenerate).toBe(false);
  });
});
