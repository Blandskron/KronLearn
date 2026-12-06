// Mocks compartidos de la plataforma para las suites E2E (gamificación, accesibilidad).
import { Page, Route } from '@playwright/test';

/**
 * Simulación de la plataforma para las suites E2E.
 *
 * Autocontenido: simula los microservicios con `page.route`, respetando los contratos de
 * kronlearn_shared.contracts (gamification, challenges). Gamificación se simula con estado
 * (saldo, ledger, ranking) para recorrer flujos completos sin depender del stack Docker.
 */

export const USER = 'e2e-ana';
/** Origen del frontend bajo prueba (dev server o stack Docker vía KRONLEARN_E2E_URL). */
export const ORIGIN = new URL(process.env['KRONLEARN_E2E_URL'] || 'http://localhost:4200').origin;

export function fakeJwt(sub: string): string {
  const b64 = (o: object) => Buffer.from(JSON.stringify(o)).toString('base64url');
  return `${b64({ alg: 'none', typ: 'JWT' })}.${b64({ sub, groups: ['student'], exp: 4102444800 })}.firma`;
}

export interface Tx {
  id: string;
  delta: number;
  balance_after: number;
  source: string;
  source_ref: string | null;
  reason: string;
  created_at: string;
}

export class FakeGamification {
  total = 4980;
  down = false;
  showInLeaderboard = true;
  ledger: Tx[] = [
    {
      id: 'tx-1',
      delta: 4980,
      balance_after: 4980,
      source: 'migration',
      source_ref: null,
      reason: 'Saldo de apertura al crear el ledger',
      created_at: '2026-12-01T12:00:00Z',
    },
  ];

  award(delta: number, source: string, reason: string): void {
    this.total += delta;
    this.ledger.unshift({
      id: `tx-${this.ledger.length + 1}`,
      delta,
      balance_after: this.total,
      source,
      source_ref: null,
      reason,
      created_at: new Date().toISOString(),
    });
  }

  balance() {
    const step = 5000;
    const names = ['Explorador', 'Practicante', 'Especialista', 'Estratega', 'Maestro'];
    const level = Math.min(Math.floor(this.total / step), 4) + 1;
    const tier = (l: number) => ({ level: l, code: names[l - 1].toLowerCase(), name: names[l - 1], min_points: (l - 1) * step });
    const next = level < 5 ? tier(level + 1) : null;
    return {
      user_ref: USER,
      total_points: this.total,
      tier: tier(level),
      next_tier: next,
      points_to_next_tier: next ? next.min_points - this.total : null,
      tier_progress: next ? (this.total - (level - 1) * step) / step : 1,
    };
  }
}

/** Árbol de learning-paths (`CourseTreeContract` 1.0.0) que usan lista de cursos, workspace y dashboard. */
export const LEARNING_PATHS_TREE = [
  {
    schema_version: '1.0.0', course_id: 'c1', topic: 'Python', title: 'Python desde cero', description: 'Variables y bucles',
    source: 'blueprint', certifiable: true, completed: false, completed_at: null, certificate_code: null,
    levels: [
      { id: 'lvl-1', order_index: 1, title: 'Variables', passing_threshold: 70, state: 'available', best_score: null },
      { id: 'lvl-2', order_index: 2, title: 'Bucles', passing_threshold: 70, state: 'locked', best_score: null },
    ],
  },
];

export function json(route: Route, body: unknown, status = 200) {
  return route.fulfill({
    status,
    contentType: 'application/json',
    headers: {
      'Access-Control-Allow-Origin': ORIGIN,
      'Access-Control-Allow-Credentials': 'true',
    },
    body: JSON.stringify(body),
  });
}

export async function mockPlatform(page: Page, game: FakeGamification, opts: { rankingOutsideTop?: boolean } = {}) {
  await page.route(/http:\/\/localhost:80\d\d\/.*/, async (route) => {
    const req = route.request();
    const url = new URL(req.url());
    const path = url.pathname;

    if (req.method() === 'OPTIONS') {
      return route.fulfill({
        status: 204,
        headers: {
          'Access-Control-Allow-Origin': ORIGIN,
          'Access-Control-Allow-Credentials': 'true',
          'Access-Control-Allow-Headers': '*',
          'Access-Control-Allow-Methods': 'GET,POST,PUT,PATCH,DELETE',
        },
      });
    }

    // Auth: sesión restaurada por cookie (refresh) y perfil del usuario.
    if (path === '/auth/refresh/') return json(route, { access: fakeJwt(USER), access_token: fakeJwt(USER) });
    if (path === '/auth/me/') return json(route, { id: 1, username: 'ana', email: 'ana@example.com', is_active: true, groups: ['student'] });

    // Gamificación (contratos de kronlearn_shared.contracts.gamification).
    if (path.startsWith('/api/v1/gamification/')) {
      if (game.down) return json(route, { error_code: 'service_unavailable', message: 'caído' }, 503);
      const sub = path.replace('/api/v1/gamification', '');
      if (sub === '/points/me') return json(route, game.balance());
      if (sub === '/preferences/me') {
        if (req.method() === 'PUT') game.showInLeaderboard = !!req.postDataJSON().show_in_leaderboard;
        return json(route, { show_in_leaderboard: game.showInLeaderboard });
      }
      if (sub === '/points/me/history') {
        const limit = Number(url.searchParams.get('limit') ?? 20);
        const offset = Number(url.searchParams.get('offset') ?? 0);
        const items = game.ledger.slice(offset, offset + limit);
        return json(route, { items, next_offset: offset + limit < game.ledger.length ? offset + limit : null });
      }
      if (sub === '/badges/me') {
        return json(route, {
          user_ref: USER,
          total_points: game.total,
          items: ['Explorador', 'Practicante', 'Especialista', 'Estratega', 'Maestro'].map((title, i) => ({
            code: `BADGE-TIER-${i + 1}-${title.toUpperCase()}`,
            kind: 'tier',
            title,
            level: i + 1,
            required_points: i * 5000,
            unlocked: game.total >= i * 5000,
            awarded_at: null,
          })),
        });
      }
      if (sub === '/streak/me') {
        return json(route, {
          user_ref: USER,
          current_streak: 2,
          longest_streak: 4,
          freeze_available: 1,
          timezone: 'America/Santiago',
          last_study_date: '2026-12-04',
          studied_today: false,
          at_risk: true,
          active_dates: ['2026-12-03'],
        });
      }
      if (sub === '/ranking') {
        const top = Array.from({ length: 10 }, (_, i) => ({
          rank: i + 1,
          handle: `anon:${(1000 + i).toString(16)}`,
          total_points: 20000 - i * 1000,
          is_me: false,
        }));
        return json(route, top);
      }
      if (sub === '/ranking/me') {
        return json(route, {
          rank: opts.rankingOutsideTop ? 57 : 3,
          handle: 'anon:yo',
          total_points: game.total,
          is_me: true,
          hidden: !game.showInLeaderboard,
        });
      }
    }

    if (path === '/api/v1/challenges/leagues/weekly') {
      return json(route, [
        { rank: 1, handle: 'anon:aaa', wins: 3, points: 270, is_me: false },
        { rank: 2, handle: 'anon:yo', wins: 1, points: 90, is_me: true },
      ]);
    }

    // learning-paths: perfil, preguntas y evaluación del nivel (aprueba y otorga XP en gamificación).
    if (path === '/api/v1/profile/me') {
      return json(route, {
        schema_version: '1.1.0', profile_id: 'p-1', user_ref: USER, target_topic: 'Python', learning_goals: ['Automatizar'],
        age_band: 'adult', prior_knowledge_level: 'beginner', experience_summary: null, interests: [], motivations: [],
        preferred_modalities: ['interactive'], pace: 'moderate', language: 'es', status: 'diagnosed',
        cognitive_profile: { learning_style: 'kinesthetic', analytical_vs_practical: 'practical', attention_span_minutes: 20,
          preferred_complexity: 'project_based', notes: null },
        updated_at: '2026-12-05T00:00:00Z',
      });
    }
    if (path === '/api/v1/levels/me') return json(route, LEARNING_PATHS_TREE);
    if (path === '/api/v1/levels/me/summary') {
      return json(route, { schema_version: '1.0.0', user_ref: USER, courses_total: 1, courses_completed: 0, levels_total: 2, levels_passed: 1, certificates: 0 });
    }
    if (path === '/api/v1/levels/lvl-1/questions') {
      return json(route, [
        { id: 'q1', level_id: 'lvl-1', prompt: '¿Qué imprime print(1 + 1)?', options: { A: '2', B: '11', C: 'Error', D: '1' } },
      ]);
    }
    if (path === '/api/v1/levels/evaluate' && req.method() === 'POST') {
      game.award(50, 'level_passed', 'Nivel completado: Variables');
      return json(route, {
        level_id: 'lvl-1',
        course_id: 'c1',
        score: 100,
        threshold: 70,
        passed: true,
        course_completed: false,
        feedback: '¡Nivel superado!',
        certificate_code: null,
        certifiable: true,
        question_results: [{ question_id: 'q1', correct: true, explanation: '' }],
      });
    }
    if (path === '/api/v1/privacy/notice') {
      return json(route, { policy_version: '2026.12.1', controller: 'KronLearn', purposes: [], rights: [] });
    }
    if (path.includes('/notifications/')) return json(route, { items: [], total: 0, limit: 20, offset: 0 });

    return json(route, {});
  });
}
