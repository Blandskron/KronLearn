export interface LeadershipAnswer {
  id: number;
  user_ref: string;
  user_name?: string;
  content: string;
}

export interface LeadershipQuestion {
  id: number;
  text: string;
  created_at: string;
  answers: LeadershipAnswer[];
}
