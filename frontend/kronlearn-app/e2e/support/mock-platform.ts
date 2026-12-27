// Mocks compartidos de la plataforma para las suites E2E (gamificación, accesibilidad).
import { Page, Route } from '@playwright/test';

/**
 * Simulación de la plataforma para las suites E2E.
 *
 * Autocontenido: simula los microservicios con `page.route`, respetando los contratos de
 * kronlearn_shared.contracts (gamification, challenges, notifications). Gamificación y notificaciones
 * se simulan con estado para recorrer flujos completos sin depender del stack Docker.
 */

export const USER = 'e2e-ana';
export const KRONIAM_ISSUER = 'http://localhost:8080';
export const KRONIAM_CLIENT_ID = 'kronlearn-e2e-frontend';
/** Origen del frontend bajo prueba (dev server o stack Docker vía KRONLEARN_E2E_URL). */
export const ORIGIN = new URL(process.env['KRONLEARN_E2E_URL'] || 'http://localhost:4200').origin;

export function fakeIdToken(
  sub: string,
  opts: { username?: string; email?: string; roles?: string[]; organization?: string; nonce?: string } = {}
): string {
  const b64 = (o: object) => Buffer.from(JSON.stringify(o)).toString('base64url');
  return `${b64({ alg: 'RS256', typ: 'JWT' })}.${b64({
    iss: KRONIAM_ISSUER,
    aud: KRONIAM_CLIENT_ID,
    sub,
    name: opts.username ?? 'ana',
    email: opts.email ?? 'ana@example.com',
    organization: opts.organization ?? 'org-e2e',
    roles: opts.roles ?? ['user'],
    nonce: opts.nonce ?? 'e2e-nonce',
    exp: 4102444800,
  })}.firma`;
}

export function fakeJwt(sub: string): string {
  return fakeIdToken(sub);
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

/** Aviso con el formato de `NotificationOutContract` (kronlearn_shared.contracts.notifications). */
export interface FakeNotification {
  id: number;
  user_ref: string;
  type: string;
  payload: Record<string, unknown> & { message?: string };
  is_read: boolean;
  created_at: string;
  read_at: string | null;
}

/** notifications-service con estado: lista, conteo, marcar una o todas y fallos a pedido. */
export class FakeNotifications {
  items: FakeNotification[] = [];
  /** El próximo PATCH /{id}/read responde 502 (para probar la reversión optimista). */
  failNextRead = false;
  private nextId = 1;

  /** Agrega un aviso como el más reciente. */
  add(type: string, message: string, extra: Record<string, unknown> = {}, minutesAgo = 0): FakeNotification {
    const item: FakeNotification = {
      id: this.nextId++,
      user_ref: USER,
      type,
      payload: { message, ...extra },
      is_read: false,
      created_at: new Date(Date.now() - minutesAgo * 60_000).toISOString(),
      read_at: null,
    };
    this.items.unshift(item);
    return item;
  }

  /** `count` avisos de sistema no leídos, del más antiguo al más reciente. */
  seed(count: number): this {
    for (let i = count; i > 0; i--) this.add('system', `Aviso de prueba ${count - i + 1}`, {}, i);
    return this;
  }

  unread(): number {
    return this.items.filter((n) => !n.is_read).length;
  }

  async handle(route: Route, method: string, path: string, params: URLSearchParams): Promise<void> {
    const sub = path.replace('/api/v1/notifications', '');
    if (sub === '/me/unread-count') return json(route, { unread_count: this.unread() });
    if (sub === '/me') {
      const limit = Number(params.get('limit') ?? 20);
      const offset = Number(params.get('offset') ?? 0);
      const pool = params.get('only_unread') === 'true' ? this.items.filter((n) => !n.is_read) : this.items;
      return json(route, {
        items: pool.slice(offset, offset + limit),
        total: pool.length,
        limit,
        offset,
        unread_count: this.unread(),
      });
    }
    if (sub === '/mark-all-read' && method === 'POST') {
      const pending = this.items.filter((n) => !n.is_read);
      pending.forEach((n) => Object.assign(n, { is_read: true, read_at: new Date().toISOString() }));
      return json(route, { updated: pending.length });
    }
    const read = /^\/(\d+)\/read$/.exec(sub);
    if (read && method === 'PATCH') {
      if (this.failNextRead) {
        this.failNextRead = false;
        return json(route, { error_code: 'bad_gateway', message: 'caído' }, 502);
      }
      const item = this.items.find((n) => n.id === Number(read[1]));
      if (!item) return json(route, { error_code: 'not_found', message: 'Notificación no encontrada' }, 404);
      if (!item.is_read) Object.assign(item, { is_read: true, read_at: new Date().toISOString() });
      return json(route, item);
    }
    return json(route, { error_code: 'not_found', message: 'Ruta no simulada' }, 404);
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

export async function mockPlatform(
  page: Page,
  game: FakeGamification,
  opts: {
    rankingOutsideTop?: boolean;
    notifications?: FakeNotifications;
    roles?: string[];
    username?: string;
  } = {}
) {
  const notifications = opts.notifications ?? new FakeNotifications();
  const roles = opts.roles ?? ['user'];
  const username = opts.username ?? 'ana';
  let lastNonce = 'e2e-nonce';

  // Simula una pestaña con sesión SSO activa en KronIAM para que AuthGuard restaure con prompt=none.
  await page.addInitScript(() => {
    sessionStorage.setItem('kronlearn.oidc.session_active', '1');
  });

  await page.route('**/kroniam-config.json', (route) =>
    json(route, {
      issuer: KRONIAM_ISSUER,
      clientId: KRONIAM_CLIENT_ID,
      resource: ORIGIN,
      redirectUri: `${ORIGIN}/auth/callback`,
      postLogoutRedirectUri: `${ORIGIN}/login`,
    })
  );

  await page.route(`${KRONIAM_ISSUER}/**`, async (route) => {
    const req = route.request();
    const url = new URL(req.url());
    if (req.method() === 'OPTIONS') {
      return route.fulfill({
        status: 204,
        headers: {
          'Access-Control-Allow-Origin': ORIGIN,
          'Access-Control-Allow-Headers': '*',
          'Access-Control-Allow-Methods': 'GET,POST',
        },
      });
    }
    if (url.pathname === '/.well-known/openid-configuration') {
      return json(route, {
        issuer: KRONIAM_ISSUER,
        authorization_endpoint: `${KRONIAM_ISSUER}/oauth/authorize`,
        token_endpoint: `${KRONIAM_ISSUER}/oauth/token`,
        end_session_endpoint: `${KRONIAM_ISSUER}/oauth/logout`,
        prompt_values_supported: ['none', 'create'],
      });
    }
    if (url.pathname === '/oauth/authorize') {
      const state = url.searchParams.get('state') ?? '';
      lastNonce = url.searchParams.get('nonce') ?? 'e2e-nonce';
      const redirectUri = url.searchParams.get('redirect_uri') ?? `${ORIGIN}/auth/callback`;
      const target = `${redirectUri}?code=e2e-code&state=${encodeURIComponent(state)}&iss=${encodeURIComponent(KRONIAM_ISSUER)}`;
      return route.fulfill({ status: 302, headers: { Location: target } });
    }
    if (url.pathname === '/oauth/token' && req.method() === 'POST') {
      return json(route, {
        access_token: 'opaque-e2e-access-token',
        id_token: fakeIdToken(USER, { username, roles, nonce: lastNonce }),
        refresh_token: 'opaque-e2e-refresh-token',
        expires_in: 600,
      });
    }
    return json(route, {});
  });

  await page.route(/http:\/\/localhost:80\d\d\/.*/, async (route) => {
    const req = route.request();
    const url = new URL(req.url());
    const path = url.pathname;
    if (url.port === '8080') return route.fallback();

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
    if (path.startsWith('/api/v1/notifications/')) return notifications.handle(route, req.method(), path, url.searchParams);

    return json(route, {});
  });
}
