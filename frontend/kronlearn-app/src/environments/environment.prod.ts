/**
 * KronLearn Environment Configuration — PRODUCTION
 * Autenticación gestionada por KronIAM (OpenID Connect + PKCE S256).
 * En contenedor, /kroniam-config.json sobrescribe estos valores en tiempo de arranque.
 */

export const environment = {
  production: true,

  apiGatewayPrefix: '',

  kroniam: {
    issuer: 'http://localhost:8080',
    clientId: '',
    resource: 'http://localhost:4200',
    redirectUri: 'http://localhost:4200/auth/callback',
    postLogoutRedirectUri: 'http://localhost:4200/login',
  },

  services: {
    profile:       '/api/profile',
    gamification:  '/api/gamification',
    levels:        '/api/levels',
    activities:    '/api/activities',
    notifications: '/api/notifications',
    evaluation:    '/api/evaluation',
    curriculum:    '/api/curriculum',
    training:      '/api/curriculum',
    certificates:  '/api/certificates',
    coaching:      '/api/coaching',
    challenges:    '/api/challenges',
  },
};
