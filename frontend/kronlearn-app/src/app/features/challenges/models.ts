export type ChallengeStatus = 'sent' | 'accepted' | 'rejected' | 'cancelled' | 'completed';

export type ChallengeRoleFilter = 'all' | 'sent' | 'received';

export interface ChallengeOut {
  id: string;
  challenger_ref: string;
  challenged_ref: string;
  topic: string;
  course_id?: string | null;
  level_id?: string | null;
  message?: string | null;
  status: ChallengeStatus;
  created_at: string;
  updated_at: string;
}

export interface ChallengeSendIn {
  challenged_ref: string;
  topic: string;
  course_id?: string | null;
  level_id?: string | null;
  message?: string | null;
}

/** Referencia mínima a un curso (kronlearn-shared `CourseRefContract`). */
export interface AvailableChallengeCourse {
  course_id: string;
  title: string;
  topic: string;
}

export interface AvailableChallengesOut {
  topic: string;
  courses: AvailableChallengeCourse[];
}

export interface ChallengeScoreSubmitIn {
  correct_answers: number;
  total_questions: number;
}

export interface ChallengeDuelScoreOut {
  challenge_id: string;
  status: ChallengeStatus;
  scores: Record<string, number>;
  winner_handle: string | null;
  is_tie: boolean;
}

/** Entrada de la liga semanal. `points` es el puntaje de liga (suma de % de acierto en duelos), no XP. */
export interface WeeklyLeagueEntryOut {
  rank: number;
  handle: string;
  wins: number;
  points: number;
  /** Fila de quien consulta (challenges-service ≥ kronlearn-shared 0.4.0). */
  is_me?: boolean;
}
