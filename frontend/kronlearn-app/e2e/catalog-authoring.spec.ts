import AxeBuilder from '@axe-core/playwright';
import { Browser, Page, Route, expect, test } from '@playwright/test';
import { FakeGamification, ORIGIN, mockPlatform } from './support/mock-platform';

/**
 * Auditoría learning-paths, Ciclo 5: el instructor publica un curso del catálogo y un estudiante se inscribe y lo
 * completa. Un único FakeCatalog simula learning-paths para los dos navegadores (instructor y estudiante).
 */
function reply(route: Route, body: unknown, status = 200) {
  return route.fulfill({
    status,
    contentType: 'application/json',
    headers: { 'Access-Control-Allow-Origin': ORIGIN, 'Access-Control-Allow-Credentials': 'true' },
    body: JSON.stringify(body),
  });
}

type Question = { prompt: string; options: Record<string, string>; correct_option: string | null; explanation: string };

class FakeCatalog {
  status: 'draft' | 'published' = 'draft';
  version: number | null = null;
  draft = {
    topic: 'SQL',
    title: 'SQL práctico',
    description: 'Consultas desde cero',
    levels: [
      {
        title: 'SELECT',
        content_markdown: '',
        estimated_minutes: 20,
        learning_objectives: ['Leer filas'],
        passing_threshold: 70,
        questions: Array.from({ length: 10 }, (_, i): Question => ({
          prompt: `¿Cuál es la opción ${i + 1}?`,
          options: { A: `Correcta ${i + 1}`, B: `Distractor ${i + 1}`, C: '', D: '' },
          correct_option: i === 0 ? null : 'A', // a la primera le falta la clave
          explanation: `La opción ${i + 1} es la correcta.`,
        })),
      },
    ],
  };
  enrolled = false;
  passed = false;
  reviews = [
    {
      id: 'rev-1', course_id: 'c-otro', catalog_course_id: 'cat-1', course_title: 'SQL práctico', student_name: 'Grace Hopper',
      average_score: 95, status: 'pending', note: '', requested_at: '2026-12-06T10:00:00Z', decided_at: null, certificate_code: null,
    },
  ];

  issues(): string[] {
    return this.draft.levels.flatMap((lvl, li) =>
      lvl.questions
        .map((q, qi) => (q.correct_option ? null : `Lección ${li + 1}, pregunta ${qi + 1}: elige la respuesta correcta.`))
        .filter((x): x is string => !!x)
    );
  }

  authoring() {
    return {
      id: 'cat-1', ...this.draft, status: this.status, published_version: this.version, has_unpublished_changes: false,
      versions: this.version ? [{ version: 1, published_at: '2026-12-06T12:00:00Z', enrollments: this.enrolled ? 1 : 0 }] : [],
      enrollments_total: this.enrolled ? 1 : 0, pending_reviews: this.reviews.filter((r) => r.status === 'pending').length,
      publish_issues: this.issues(), certifiable_when_published: false, updated_at: '2026-12-06T12:00:00Z',
    };
  }

  tree() {
    if (!this.enrolled) return [];
    return [
      {
        schema_version: '1.0.0', course_id: 'mine-1', topic: 'SQL', title: 'SQL práctico', description: '', source: 'catalog',
        certifiable: false, completed: this.passed, completed_at: null, certificate_code: null,
        levels: [{ id: 'lvl-cat-1', order_index: 1, title: 'SELECT', passing_threshold: 70, state: this.passed ? 'passed' : 'available', best_score: this.passed ? 100 : null }],
      },
    ];
  }
}

async function mockLearningPaths(page: Page, fake: FakeCatalog, groups: string[]) {
  await mockPlatform(page, new FakeGamification());
  // activities: la lectura que learning-paths sincronizó al inscribir (la del autor)
  await page.route(/http:\/\/localhost:8004\/api\/v1\/activities\/(\?.*)?$/, (route) =>
    route.request().method() === 'OPTIONS'
      ? route.fallback()
      : reply(route, fake.enrolled ? [{
          id: 'act-1', level_id: 'lvl-cat-1', course_id: 'mine-1', topic: 'SQL', title: 'Lección 1: SELECT', kind: 'lesson',
          instructions: "Lee la lección 'SELECT' y luego responde su evaluación.", content_markdown: fake.draft.levels[0].content_markdown,
          estimated_minutes: fake.draft.levels[0].estimated_minutes, metadata: { order_index: 1, source: 'catalog' },
          created_at: '2026-12-06T12:00:00Z', my_progress: null,
        }] : [])
  );
  await page.route(/http:\/\/localhost:80\d\d\/auth\/me\/$/, (route) =>
    route.request().method() === 'OPTIONS'
      ? route.fallback()
      : reply(route, { id: 1, username: groups.includes('instructor') ? 'ada' : 'ana', email: 'x@example.com', is_active: true, groups })
  );
  await page.route(/http:\/\/localhost:8003\/api\/v1\/levels\/.*/, async (route) => {
    const req = route.request();
    if (req.method() === 'OPTIONS') return route.fallback();
    const path = new URL(req.url()).pathname.replace('/api/v1/levels', '');
    const m = req.method();
    if (path === '/catalog/authoring' && m === 'GET') {
      const a = fake.authoring();
      return reply(route, [{ id: a.id, topic: a.topic, title: a.title, status: a.status, published_version: a.published_version,
        has_unpublished_changes: false, enrollments_total: a.enrollments_total, pending_reviews: a.pending_reviews, updated_at: a.updated_at }]);
    }
    if (path === '/catalog/authoring/cat-1' && m === 'GET') return reply(route, fake.authoring());
    if (path === '/catalog/authoring/cat-1' && m === 'PUT') {
      const body = req.postDataJSON();
      fake.draft = { topic: body.topic, title: body.title, description: body.description, levels: body.levels };
      return reply(route, fake.authoring());
    }
    if (path === '/catalog/authoring/cat-1/publish' && m === 'POST') {
      if (fake.issues().length) return reply(route, { detail: { code: 'catalog_not_publishable', message: fake.issues()[0] } }, 422);
      fake.status = 'published';
      fake.version = 1;
      return reply(route, fake.authoring());
    }
    if (path === '/catalog/reviews' && m === 'GET') {
      const status = new URL(req.url()).searchParams.get('status') ?? 'pending';
      return reply(route, fake.reviews.filter((r) => r.status === status));
    }
    if (path === '/catalog/reviews/rev-1/approve' && m === 'POST') {
      Object.assign(fake.reviews[0], { status: 'approved', certificate_code: 'CERT-CAT-1', decided_at: '2026-12-06T13:00:00Z' });
      return reply(route, fake.reviews[0]);
    }
    if (path === '/catalog' && m === 'GET') {
      if (fake.status !== 'published') return reply(route, []);
      return reply(route, [{ id: 'cat-1', topic: 'SQL', title: 'SQL práctico', description: 'Consultas desde cero', version: 1,
        levels: ['SELECT'], certifiable: false, enrolled: fake.enrolled, course_id: fake.enrolled ? 'mine-1' : null }]);
    }
    if (path === '/catalog/cat-1/enroll' && m === 'POST') {
      const created = !fake.enrolled;
      fake.enrolled = true;
      return reply(route, fake.tree()[0], created ? 201 : 200);
    }
    if (path === '/me') return reply(route, fake.tree());
    if (path === '/lvl-cat-1/questions') {
      return reply(route, fake.draft.levels[0].questions.map((q, i) => ({
        id: `q${i + 1}`, level_id: 'lvl-cat-1', prompt: q.prompt, options: { A: q.options['A'], B: q.options['B'] },
      })));
    }
    if (path === '/evaluate' && m === 'POST') {
      fake.passed = true;
      return reply(route, {
        level_id: 'lvl-cat-1', course_id: 'mine-1', score: 100, threshold: 70, passed: true, course_completed: true,
        feedback: "¡Nivel 'SELECT' superado con 100.0%! Este curso del catálogo tiene menos de 10 lecciones: es de práctica y no otorga puntos ni certificado.",
        certificate_code: null, certificate_review: null, certifiable: false,
        question_results: Array.from({ length: 10 }, (_, i) => ({ question_id: `q${i + 1}`, correct: true, explanation: '' })),
      });
    }
    return route.fallback();
  });
}

async function newPage(browser: Browser, fake: FakeCatalog, groups: string[]): Promise<Page> {
  const page = await (await browser.newContext()).newPage();
  await mockLearningPaths(page, fake, groups);
  return page;
}

async function expectNoSeriousA11yIssues(page: Page) {
  const result = await new AxeBuilder({ page }).include('#main-content').withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']).analyze();
  const serious = result.violations
    .filter((v) => v.impact === 'serious' || v.impact === 'critical')
    .map((v) => `${v.id}: ${v.nodes.map((n) => n.target.join(' ')).join(', ')}`);
  expect(serious).toEqual([]);
}

test.describe('Catálogo y autoría (Ciclo 5)', () => {
  test('el instructor publica, el estudiante se inscribe y lo completa', async ({ browser }) => {
    const fake = new FakeCatalog();

    // Instructor: abre su borrador, ve qué falta, elige la clave que faltaba y publica
    const author = await newPage(browser, fake, ['instructor']);
    await author.goto('/autoria');
    await author.getByRole('link', { name: 'SQL práctico' }).click();
    await expect(author).toHaveURL(/\/autoria\/cat-1$/);
    await expect(author.getByRole('heading', { name: 'Falta para publicar (1)' })).toBeVisible();
    await expect(author.getByText('Lección 1, pregunta 1: elige la respuesta correcta.')).toBeVisible();
    await expectNoSeriousA11yIssues(author);

    const firstQuestion = author.getByRole('group', { name: 'Pregunta 1', exact: true });
    await firstQuestion.getByRole('group', { name: 'Respuesta correcta' }).getByRole('radio', { name: 'A' }).check();
    await expect(author.getByText('Cambios sin guardar')).toBeVisible();
    await author.getByLabel('Lectura de la lección (Markdown)').fill('# Leer filas\n\nSELECT devuelve las filas que pides.');

    await author.getByRole('button', { name: 'Vista previa' }).click();
    await expect(author.getByRole('heading', { name: /Vista previa · Lección 1: SELECT/ })).toBeVisible();
    await author.getByRole('checkbox', { name: 'Mostrar respuestas correctas' }).check();
    await expect(author.locator('.is-key').first()).toContainText('Correcta 1');
    await author.getByRole('button', { name: 'Volver a editar' }).click();

    await author.getByRole('button', { name: 'Publicar' }).click();
    await expect(author.getByRole('status').filter({ hasText: 'Publicaste la versión 1' })).toBeAttached();
    await expect(author.getByText('Listo para publicar')).toBeVisible();
    expect(fake.draft.levels[0].questions[0].correct_option).toBe('A');

    // Estudiante: lo encuentra en el catálogo, se inscribe y aprueba la lección
    const student = await newPage(browser, fake, ['student']);
    await student.goto('/cursos/list');
    await student.getByRole('link', { name: 'Explorar el catálogo de cursos' }).click();
    await expect(student).toHaveURL(/\/cursos\/catalogo$/);
    await expectNoSeriousA11yIssues(student);
    await student.getByRole('button', { name: 'Inscribirme' }).click();
    await expect(student).toHaveURL(/\/cursos\/mine-1\/workspace$/);
    // La lectura escrita por el instructor aparece en el workspace
    await expect(student.getByText('SELECT devuelve las filas que pides.')).toBeVisible();
    await student.getByRole('button', { name: 'Evaluar esta lección' }).click();

    for (let i = 1; i <= 10; i++) {
      await student.getByRole('radio', { name: `Correcta ${i}`, exact: true }).check();
      await student.getByRole('button', { name: i < 10 ? 'Siguiente' : 'Enviar respuestas' }).click();
    }
    const done = student.getByRole('dialog', { name: '¡Completaste el curso!' });
    await expect(done).toContainText('curso de práctica');

    // El instructor ve la inscripción
    await author.goto('/autoria');
    await expect(author.getByText('1 inscrito')).toBeVisible();
  });

  test('el instructor aprueba un certificado pendiente', async ({ browser }) => {
    const fake = new FakeCatalog();
    const author = await newPage(browser, fake, ['instructor']);
    await author.goto('/autoria/revisiones');
    await expect(author.getByRole('heading', { name: 'Grace Hopper · SQL práctico' })).toBeVisible();
    await expectNoSeriousA11yIssues(author);

    await author.getByRole('button', { name: 'Rechazar' }).click();
    await expect(author.getByRole('alert')).toContainText('explica qué debe mejorar');
    await author.getByRole('button', { name: 'Aprobar y emitir certificado' }).click();
    await expect(author.getByRole('status').filter({ hasText: 'Certificado de Grace Hopper aprobado.' })).toBeAttached();
    await author.getByRole('button', { name: 'Aprobadas' }).click();
    await expect(author.getByText('Aprobado. Certificado CERT-CAT-1.')).toBeVisible();
  });

  test('un estudiante no entra a la autoría', async ({ browser }) => {
    const student = await newPage(browser, new FakeCatalog(), ['student']);
    await student.goto('/autoria');
    await expect(student).toHaveURL(/\/forbidden$/);
  });
});
