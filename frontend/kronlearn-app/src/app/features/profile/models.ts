export interface Profile {
  id: number;
  user_ref: string;
  age: number;
  country: string;
  segment: string;
}

export interface Scenario {
  id: number;
  title: string;
  description: string;
  option_a: string;
  option_b: string;
  option_c: string;
}

export interface FeedbackSummary {
  perfil: string;
  liderazgo_emocional: string;
  toma_de_decisiones_eticas: string;
  comunicacion_efectiva: string;
}

export interface Feedback {
  id: number;
  profile_id: number;
  summary: FeedbackSummary;
  recommended_speed: string;
}

export interface InitResponse {
  profile: Profile;
  scenarios: Scenario[];
}

export interface AnswerItem {
  scenario_id: string | number;
  selected_option: 'A' | 'B' | 'C' | 'option_a' | 'option_b' | 'option_c';
}

export interface AnswersPayload {
  profile_id?: string | number;
  answers: AnswerItem[];
}

export interface FeedbackResponse {
  profile?: Profile;
  learner_profile?: Profile;
  feedback?: Feedback;
  diagnostic_summary?: string;
}
