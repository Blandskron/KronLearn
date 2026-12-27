// Prueba de carga del leaderboard (objetivo: p95 < 150 ms con 100.000 usuarios).
//
// docker run --rm -i --network <red-del-compose> -v "$PWD:/scripts" \
//   -e BASE_URL=http://gamification:8002 grafana/k6 run /scripts/leaderboard.k6.js
//
// Requiere: seed_leaderboard.sql aplicado, tokens.json de make_tokens.py y, durante la prueba,
// RATE_LIMIT_READS_PER_MINUTE=0 en gamification (si no, el límite por usuario responde 429).
import http from 'k6/http';
import { check } from 'k6';
import { SharedArray } from 'k6/data';

const BASE = `${__ENV.BASE_URL || 'http://localhost:8002'}/api/v1/gamification`;
const tokens = new SharedArray('tokens', () => JSON.parse(open(__ENV.TOKENS_FILE || './tokens.json')));

export const options = {
  scenarios: {
    leaderboard: {
      executor: 'ramping-arrival-rate',
      startRate: 20,
      timeUnit: '1s',
      preAllocatedVUs: 50,
      maxVUs: 300,
      stages: [
        { target: 100, duration: '30s' },
        { target: 200, duration: '2m' },
        { target: 0, duration: '15s' },
      ],
    },
  },
  thresholds: {
    'http_req_duration{endpoint:ranking}': ['p(95)<150'],
    'http_req_duration{endpoint:ranking_me}': ['p(95)<150'],
    http_req_failed: ['rate<0.01'],
  },
};

export default function () {
  const token = tokens[Math.floor(Math.random() * tokens.length)];
  const params = (endpoint) => ({ headers: { Authorization: `Bearer ${token}` }, tags: { endpoint } });

  // 80 % ve las primeras páginas; el resto navega más profundo (offset máximo permitido: 10.000).
  const page = Math.random() < 0.8 ? Math.floor(Math.random() * 3) : Math.floor(Math.random() * 100);
  const ranking = http.get(`${BASE}/ranking?limit=20&offset=${page * 20}`, params('ranking'));
  check(ranking, { 'ranking 200': (r) => r.status === 200 });

  const me = http.get(`${BASE}/ranking/me`, params('ranking_me'));
  check(me, { 'ranking/me 200': (r) => r.status === 200 && r.json('rank') > 0 });
}
