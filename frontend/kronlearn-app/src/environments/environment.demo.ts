/**
 * KronLearn Environment Configuration (Demo con Proxy)
 * Autenticación gestionada por KronIAM (OpenID Connect + PKCE S256).
 */

export const environment = {
  production: false,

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
