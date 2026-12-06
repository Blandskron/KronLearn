import AxeBuilder from '@axe-core/playwright';
import { Page, Route, expect, test } from '@playwright/test';
import { FakeGamification, ORIGIN, mockPlatform } from './support/mock-platform';

/**
 * Auditoría learning-paths, Ciclo 4: un único recorrido accesible, de la lista al certificado, solo con teclado
 * y sin violaciones serias de axe en lista, workspace, cuestionario y resultado.
 *
 * El curso de prueba tiene dos lecciones de una pregunta: aprobar la primera desbloquea la segunda y aprobar la
 * segunda completa el curso con certificado.
 */
function reply(route: Route, body: unknown, status = 200) {
  return route.fulfill({
    status,
    contentType: 'application/json',
    headers: { 'Access-Control-Allow-Origin': ORIGIN, 'Access-Control-Allow-Credentials': 'true' },
    body: JSON.stringify(body),
  });
}

class FakeCourse {
  passed = new Set<string>();

  tree() {
    const state = (id: string, prev: string | null) =>
      this.passed.has(id) ? 'passed' : !prev || this.passed.has(prev) ? 'available' : 'locked';
    const done = this.passed.size === 2;
    return [
      {
        schema_version: '1.0.0', course_id: 'c1', topic: 'Python', title: 'Python desde cero', description: 'Variables y bucles',
        source: 'blueprint', question_source: 'llm', certifiable: true, completed: done,
        completed_at: done ? '2026-12-05T12:00:00Z' : null, certificate_code: done ? 'CERT-E2E-PY' : null,
        levels: [
          { id: 'lvl-1', order_index: 1, title: 'Variables', passing_threshold: 70, state: state('lvl-1', null), best_score: this.passed.has('lvl-1') ? 100 : null },
          { id: 'lvl-2', order_index: 2, title: 'Bucles', passing_threshold: 70, state: state('lvl-2', 'lvl-1'), best_score: this.passed.has('lvl-2') ? 100 : null },
        ],
      },
    ];
  }

  evaluate(levelId: string) {
    this.passed.add(levelId);
    const done = this.passed.size === 2;
    return {
      level_id: levelId, course_id: 'c1', score: 100, threshold: 70, passed: true, course_completed: done,
      feedback: '¡Nivel superado con 100.0%!', certificate_code: done ? 'CERT-E2E-PY' : null, certifiable: true,
      question_results: [{ question_id: `${levelId}-q1`, correct: true, explanation: '' }],
    };
  }
}

async function mockCourse(page: Page, course: FakeCourse) {
  await mockPlatform(page, new FakeGamification());
  // Registradas después de mockPlatform: Playwright las consulta primero.
  await page.route(/http:\/\/localhost:8003\/api\/v1\/levels\/.*/, async (route) => {
    const req = route.request();
    if (req.method() === 'OPTIONS') return route.fallback();
    const path = new URL(req.url()).pathname;
    if (path === '/api/v1/levels/me') return reply(route, course.tree());
    const questions = path.match(/^\/api\/v1\/levels\/(lvl-\d)\/questions$/);
    if (questions) {
      const id = questions[1];
      return reply(route, [
        { id: `${id}-q1`, level_id: id, prompt: id === 'lvl-1' ? '¿Qué guarda una variable?' : '¿Qué repite un bucle?',
          options: { A: 'Un valor', B: 'Nada', C: 'Un error', D: 'Un archivo' } },
      ]);
    }
    if (path === '/api/v1/levels/evaluate' && req.method() === 'POST') {
      return reply(route, course.evaluate(req.postDataJSON().level_id));
    }
    return route.fallback();
  });
}

async function expectNoSeriousA11yIssues(page: Page, scope = '#main-content') {
  const result = await new AxeBuilder({ page })
    .include(scope)
    .withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa'])
    .analyze();
  const serious = result.violations
    .filter((v) => v.impact === 'serious' || v.impact === 'critical')
    .map((v) => `${v.id}: ${v.nodes.map((n) => n.target.join(' ')).join(', ')}`);
  expect(serious).toEqual([]);
}

/** Responde la pregunta actual eligiendo «Un valor» y envía, todo con teclado. */
async function answerWithKeyboard(page: Page) {
  const prompt = page.locator('#kl-quiz-prompt');
  await expect(prompt).toBeFocused();
  await page.keyboard.press('Tab');
  await expect(page.getByRole('radio', { name: 'Un valor' })).toBeFocused();
  await page.keyboard.press('Space');
  await expect(page.getByRole('radio', { name: 'Un valor' })).toBeChecked();
  await page.keyboard.press('Tab');
  await expect(page.getByRole('button', { name: 'Enviar respuestas' })).toBeFocused();
  await page.keyboard.press('Enter');
}

test.describe('Experiencia de aprendizaje (Ciclo 4)', () => {
  test('de la lista al certificado solo con teclado: aprobar, ver el desbloqueo y abrir el certificado', async ({ page }) => {
    const course = new FakeCourse();
    await mockCourse(page, course);

    // Lista → workspace
    await page.goto('/cursos/list');
    const courseLink = page.getByRole('link', { name: 'Python desde cero' });
    await courseLink.focus();
    await page.keyboard.press('Enter');
    await expect(page).toHaveURL(/\/cursos\/c1\/workspace$/);

    // La lección 2 está bloqueada y lo explica; la activa es la 1
    await expect(page.locator('[aria-current="step"]')).toContainText('Variables');
    await expect(page.getByRole('button', { name: /Bucles/ })).toContainText('Bloqueada');

    // Workspace → cuestionario de la lección 1
    await page.getByRole('button', { name: 'Evaluar esta lección' }).focus();
    await page.keyboard.press('Enter');
    await expect(page).toHaveURL(/\/cursos\/niveles\/lvl-1\/preguntas$/);
    await answerWithKeyboard(page);

    // Resultado en pantalla, con el foco en el título del diálogo
    const passed = page.getByRole('dialog', { name: 'Nivel aprobado' });
    await expect(passed).toBeVisible();
    await expect(passed.getByRole('heading', { name: 'Nivel aprobado' })).toBeFocused();
    await expect(page).toHaveURL(/\/cursos\/niveles\/lvl-1\/preguntas$/);
    await page.getByRole('button', { name: 'Continuar con el curso' }).focus();
    await page.keyboard.press('Enter');

    // Desbloqueo visible: el workspace abre la lección 2, ya disponible
    await expect(page).toHaveURL(/\/cursos\/c1\/workspace$/);
    await expect(page.locator('[aria-current="step"]')).toContainText('Bucles');
    await expect(page.locator('[aria-current="step"]')).toContainText('Disponible');
    await expect(page.getByRole('button', { name: /Variables/ })).toContainText('Aprobada');

    await page.getByRole('button', { name: 'Evaluar esta lección' }).focus();
    await page.keyboard.press('Enter');
    await expect(page).toHaveURL(/\/cursos\/niveles\/lvl-2\/preguntas$/);
    await answerWithKeyboard(page);

    // Cierre del curso con celebración y enlace al certificado
    const done = page.getByRole('dialog', { name: '¡Completaste el curso!' });
    await expect(done).toContainText('Tu certificado ya está disponible.');
    await done.getByRole('button', { name: 'Ver mi certificado' }).focus();
    await page.keyboard.press('Enter');
    await expect(page).toHaveURL(/\/certificates\/preview$/);
  });

  test('el diálogo de resultado atrapa el foco y Escape lo cierra devolviendo el foco', async ({ page }) => {
    await mockCourse(page, new FakeCourse());
    await page.goto('/cursos/niveles/lvl-1/preguntas');
    await answerWithKeyboard(page);

    const dialog = page.getByRole('dialog', { name: 'Nivel aprobado' });
    await expect(dialog).toBeVisible();
    for (let i = 0; i < 5; i++) {
      await page.keyboard.press('Tab');
      expect(await dialog.evaluate((el) => el.contains(document.activeElement))).toBe(true);
    }
    await page.keyboard.press('Escape');
    await expect(dialog).toHaveCount(0);
    await expect(page.getByRole('button', { name: 'Enviar respuestas' })).toBeFocused();
  });

  test('responder sin elegir una opción muestra el error junto a la pregunta', async ({ page }) => {
    await mockCourse(page, new FakeCourse());
    await page.goto('/cursos/niveles/lvl-1/preguntas');
    await page.getByRole('button', { name: 'Enviar respuestas' }).click();
    await expect(page.getByRole('alert')).toHaveText('Elige una respuesta para continuar.');
    await expect(page.getByRole('dialog')).toHaveCount(0);
  });

  for (const theme of ['light', 'dark'] as const) {
    test(`axe · lista, workspace, cuestionario y resultado · ${theme}`, async ({ page }) => {
      await page.addInitScript((t) => localStorage.setItem('kronlearn.theme', t), theme);
      await mockCourse(page, new FakeCourse());

      await page.goto('/cursos/list');
      await page.waitForSelector('a.kl-course__link');
      await expectNoSeriousA11yIssues(page);

      await page.goto('/cursos/c1/workspace');
      await page.waitForSelector('.kl-level-item');
      await expectNoSeriousA11yIssues(page);

      await page.goto('/cursos/niveles/lvl-1/preguntas');
      await page.waitForSelector('[role="radiogroup"]');
      await expectNoSeriousA11yIssues(page);

      await page.getByRole('radio', { name: 'Un valor' }).check();
      await page.getByRole('button', { name: 'Enviar respuestas' }).click();
      await page.waitForSelector('[role="dialog"]');
      await expectNoSeriousA11yIssues(page, 'app-feedback-modal');
    });
  }
});
