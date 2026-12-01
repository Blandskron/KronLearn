/**
 *  KronLearn Environment Configuration - PRODUCTION
 * ===================================
 * Entorno de producción con nginx externo.
 *
 * El nginx externo (en el host) usa rutas con prefijo /api
 * que redirigen a los servicios Docker internos.
 *
 * Ejemplo:
 *   POST `${environment.services.auth}/auth/login`
 *   → /api/auth/auth/login → nginx externo → http://localhost:8000/auth/login
 */

export const environment = {

  production: true,

  //  Dirección base (vacío para usar rutas relativas)
  apiGatewayPrefix: '',

  // 🧩 Microservicios KronLearn (con prefijo /api para nginx externo)
  services: {
    auth:         '/api/auth', // → nginx externo → localhost:8000
    profile:      '/api/profile', // → nginx externo → localhost:8001
    gamification: '/api/gamification', // → nginx externo → localhost:8002
    levels:       '/api/levels', // → nginx externo → localhost:8003
    activities:   '/api/activities', // → nginx externo → localhost:8004
    notifications:'/api/notifications', // → nginx externo → localhost:8005
    evaluation:         '/api/evaluation', // → nginx externo → localhost:8006
    curriculum:      '/api/curriculum', // → nginx externo → localhost:8007
    training:     '/api/curriculum', // Alias para curriculum
    certificates: '/api/certificates', // → nginx externo → localhost:8008
    coaching:         '/api/coaching', // → nginx externo → localhost:8020
    challenges:   '/api/challenges', // → nginx externo → localhost:8030
  },
};
