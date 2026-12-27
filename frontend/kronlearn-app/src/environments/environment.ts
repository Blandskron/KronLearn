/**
 * KronLearn Environment Configuration (Localhost)
 * Autenticación gestionada por KronIAM (OpenID Connect + PKCE S256).
 */

export const environment = {
  production: false,

  apiGatewayPrefix: 'http://localhost',

  kroniam: {
    issuer: 'http://localhost:8080',
    clientId: '',
    resource: 'http://localhost:4200',
    redirectUri: 'http://localhost:4200/auth/callback',
    postLogoutRedirectUri: 'http://localhost:4200/login',
  },

  services: {
    profile:       'http://localhost:8001',
    gamification:  'http://localhost:8002',
    levels:        'http://localhost:8003',
    activities:    'http://localhost:8004',
    notifications: 'http://localhost:8005',
    evaluation:    'http://localhost:8006',
    curriculum:    'http://localhost:8007',
    training:      'http://localhost:8007',
    certificates:  'http://localhost:8008',
    coaching:      'http://localhost:8020',
    challenges:    'http://localhost:8030',
  },
};
