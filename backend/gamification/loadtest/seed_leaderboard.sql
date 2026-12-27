-- Siembra de carga para el leaderboard: 100.000 usuarios con saldos distribuidos (muchos empates, como en
-- producción) y un 2 % oculto. Solo para un entorno de pruebas: los user_ref usan el prefijo "load-".
-- Uso: psql "$DATABASE_URL" -v users=100000 -f seed_leaderboard.sql
\if :{?users}
\else
  \set users 100000
\endif

BEGIN;
DELETE FROM user_points WHERE user_ref LIKE 'load-%';
INSERT INTO user_points (user_ref, total_points, last_updated, hidden_from_leaderboard)
SELECT
    'load-' || g,
    -- Cola larga: la mayoría con pocos XP y unos pocos muy arriba.
    floor(power(random(), 3) * 20000)::int,
    now() - (random() * interval '30 days'),
    random() < 0.02
FROM generate_series(1, :users) AS g;
COMMIT;
ANALYZE user_points;
