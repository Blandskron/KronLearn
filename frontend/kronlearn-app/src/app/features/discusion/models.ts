export interface DebateAnswer {
  id: string;
  user_ref: string;
  author_name: string;
  content: string;
  created_at: string;
}

export interface DebateQuestion {
  id: string;
  topic: string;
  question_text: string;
  created_at: string;
  answers: DebateAnswer[];
}

/** Alias de compatibilidad hacia atrás */
export type LeadershipAnswer = DebateAnswer;
export type LeadershipQuestion = DebateQuestion;
