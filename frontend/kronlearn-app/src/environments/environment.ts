/**
 * 🌍 KronLearn Environment Configuration (Localhost)
 * ==============================================
 * Entorno de desarrollo / pruebas en máquina local.
 *
 * Angular se comunica directamente con los microservicios
 * levantados en localhost, cada uno con su propio puerto.
 *
 * Ejemplo:
 *   POST `${environment.services.auth}/auth/login`
 *   → http://localhost:8000/auth/login ✅
 */

export const environment = {
  production: false,

  // 🔗 Base local (para debug o proxy)
  apiGatewayPrefix: 'http://localhost',

  // 🧩 Microservicios KronLearn (localhost + puertos individuales)
  services: {
    auth:         'http://localhost:8000', // Auth-Service
    profile:      'http://localhost:8001', // Profile-Service
    gamification: 'http://localhost:8002', // Gamification-Service
    levels:       'http://localhost:8003', // Levels-Service
    activities:   'http://localhost:8004', // Activities-Service
    notifications:'http://localhost:8005', // Notifications-Service
    evaluation:         'http://localhost:8006', // EVALUATION-Service (IA evaluadora)
    curriculum:      'http://localhost:8007', // Curriculum-Service (Quick Training)
    training:     'http://localhost:8007', // Training alias → Curriculum
    certificates: 'http://localhost:8008', // Certificates-Service
    coaching:         'http://localhost:8020', // COACHING-Service (IA empática)

    challenges:   'http://localhost:8030', // Challenges-Service
  },
};
