// 🔹 Modelos tipados para Auth-Service

// ---- DTOs ----
export interface LoginDto {
  username: string;
  password: string;
}

export interface RegisterDto {
  username: string;
  password: string;
  email: string;
  role?: string;
}

// ---- Responses ----
export interface User {
  id: number;
  username: string;
  email: string;
  is_active: boolean;
  groups: string[];
}

export interface LoginResponse {
  user: User;
  access_token: string;
  refresh_token: string;
}

export interface RegisterResponse {
  id: number;
  username: string;
  email: string;
  is_active: boolean;
  groups: string[];
}

export interface MeResponse {
  id: number;
  username: string;
  email: string;
  is_active: boolean;
  groups: string[];
}

export interface RefreshResponse {
  access: string;
  refresh: string;
}

export interface LogoutResponse {
  message: string;
}
