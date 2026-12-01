/**
 * 🌍 KronLearn Environment Configuration (Demo con Proxy)
 * ===================================================
 * Configuración para demos usando cloudflared + proxy de Angular.
 *
 * IMPORTANTE: Usa rutas relativas que pasan por el proxy de Angular.
 * El proxy (proxy.conf.json) redirige /api/* a localhost:8XXX
 *
 * Ejemplo:
 *   POST `${environment.services.auth}/auth/login`
 *   → /api/auth/auth/login
 *   → proxy lo redirige a http://localhost:8000/auth/login ✅
 *
 * Esto soluciona el problema de Mixed Content (HTTPS → HTTP bloqueado)
 */

export const environment = {
  production: false,

  // 🔗 Base vacía para usar rutas relativas
  apiGatewayPrefix: '',

  // 🧩 Microservicios KronLearn (rutas relativas a través del proxy)
  services: {
    auth:         '/api/auth',         // → localhost:8000
    profile:      '/api/profile',      // → localhost:8001
    gamification: '/api/gamification', // → localhost:8002
    levels:       '/api/levels',       // → localhost:8003
    activities:   '/api/activities',   // → localhost:8004
    notifications:'/api/notifications',// → localhost:8005
    evaluation:         '/api/evaluation',         // → localhost:8006
    curriculum:      '/api/curriculum',      // → localhost:8007
    training:     '/api/curriculum',      // → localhost:8007 (alias)
    certificates: '/api/certificates', // → localhost:8008
    coaching:         '/api/coaching',         // → localhost:8020
    challenges:   '/api/challenges',   // → localhost:8030
  },
};
