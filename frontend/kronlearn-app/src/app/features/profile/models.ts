/**
 * Contrato de learner-profile (kronlearn_shared.contracts: LearnerProfile 1.1, ProfileSummaryContract).
 * El perfil no incluye la edad exacta: solo el tramo (`age_band`).
 */
export type KnowledgeLevel = 'none' | 'beginner' | 'intermediate' | 'advanced';
export type Pace = 'relaxed' | 'moderate' | 'intensive';
export type Modality = 'reading' | 'interactive' | 'quiz' | 'case_study' | 'project' | 'dialogue';
export type ProfileStatus = 'draft' | 'diagnosed';
export type DiagnosticOption = 'A' | 'B' | 'C';

export interface CognitiveProfile {
  learning_style: 'visual' | 'auditory' | 'reading_writing' | 'kinesthetic' | 'mixed';
  analytical_vs_practical: 'analytical' | 'balanced' | 'practical';
  attention_span_minutes: number;
  preferred_complexity: 'step_by_step' | 'conceptual' | 'project_based';
  notes: string | null;
}

export interface LearnerProfile {
  schema_version: string;
  profile_id: string;
  user_ref: string;
  target_topic: string;
  learning_goals: string[];
  age_band: 'child' | 'teen' | 'young_adult' | 'adult' | 'senior' | 'unspecified';
  prior_knowledge_level: KnowledgeLevel;
  experience_summary: string | null;
  interests: string[];
  motivations: string[];
  preferred_modalities: Modality[];
  pace: Pace;
  language: string;
  cognitive_profile: CognitiveProfile;
  status: ProfileStatus;
  updated_at: string;
}

export interface Scenario {
  id: string;
  order_index: number;
  title: string;
  description: string;
  option_a: string;
  option_b: string;
  option_c: string;
}

export interface ProfileInitPayload {
  age: number;
  target_topic: string;
  learning_goals?: string[];
  prior_knowledge_level: KnowledgeLevel;
  pace: Pace;
  language: string;
  full_name?: string;
  country?: string;
}

export interface InitResponse {
  learner_profile: LearnerProfile;
  scenarios: Scenario[];
}

export interface DiagnosticState {
  status: ProfileStatus;
  scenarios: Scenario[];
}

export interface AnswerItem {
  scenario_id: string;
  selected_option: DiagnosticOption;
}

export interface FeedbackResponse {
  learner_profile: LearnerProfile;
  diagnostic_summary: string;
  recommended_starting_focus: string[];
}

export type ProfileUpdatePayload = Partial<
  Pick<
    LearnerProfile,
    'target_topic' | 'learning_goals' | 'prior_knowledge_level' | 'pace' | 'language' | 'interests' | 'motivations'
  > & { full_name: string | null; country: string | null }
>;

/** Códigos de error de dominio (`detail.code`) que la interfaz traduce a mensajes y acciones. */
export type ProfileErrorCode =
  | 'consent_required'
  | 'minimum_age'
  | 'profile_exists'
  | 'incomplete_diagnostic'
  | 'already_diagnosed'
  | 'profile_not_found';
