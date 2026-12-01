export interface ApiError { message: string; status?: number; details?: unknown; }
export interface Pagination<T> { items: T[]; total: number; page: number; size: number; }
