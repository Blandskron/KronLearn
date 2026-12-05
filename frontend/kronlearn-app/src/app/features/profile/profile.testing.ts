// Datos de prueba del contrato de perfil (solo para specs).
import { LearnerProfile } from './models';

export function learnerProfile(overrides: Partial<LearnerProfile> = {}): LearnerProfile {
  return {
    schema_version: '1.1.0',
    profile_id: 'p-1',
    user_ref: 'u-1',
    target_topic: 'Python',
    learning_goals: ['Automatizar reportes'],
    age_band: 'adult',
    prior_knowledge_level: 'beginner',
    experience_summary: null,
    interests: [],
    motivations: [],
    preferred_modalities: ['interactive'],
    pace: 'moderate',
    language: 'es',
    cognitive_profile: {
      learning_style: 'mixed',
      analytical_vs_practical: 'balanced',
      attention_span_minutes: 20,
      preferred_complexity: 'step_by_step',
      notes: null,
    },
    status: 'diagnosed',
    updated_at: '2026-12-05T00:00:00Z',
    ...overrides,
  };
}
