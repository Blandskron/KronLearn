// 🔹 Modelos tipados de identidad y sesión (KronIAM OIDC)

// ---- DTOs ----
export interface LoginDto {
  username: string;
  password: string;
}

export interface RegisterDto {
  username: string;
  password: string;
  email: string;
}

export interface UpdateProfileDto {
  first_name?: string;
  last_name?: string;
  email?: string;
}

export interface ChangePasswordDto {
  current_password: string;
  new_password: string;
}

export interface ChangePasswordResponse {
  detail: string;
  access_token: string;
}

export interface PasswordResetRequestDto {
  email: string;
}

export interface PasswordResetConfirmDto {
  uid: string;
  token: string;
  new_password: string;
}

export interface DetailResponse {
  detail: string;
}

// ---- Responses ----
export interface User {
  id: string | number;
  username: string;
  email: string;
  is_active: boolean;
  groups: string[];
  organization?: string | null;
}

export interface LoginResponse {
  user: User;
  access_token: string;
}

export interface RegisterResponse {
  id: string | number;
  username: string;
  email: string;
  is_active: boolean;
  groups: string[];
}

export interface MeResponse {
  id: string | number;
  username: string;
  email: string;
  is_active: boolean;
  groups: string[];
  organization?: string | null;
}

/** El refresh token rota en la cookie HttpOnly; el cuerpo solo trae el access token. */
export interface RefreshResponse {
  access: string;
  access_token?: string;
}

export interface LogoutResponse {
  message: string;
}
