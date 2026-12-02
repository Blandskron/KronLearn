import { Injectable, inject } from '@angular/core';
import { HttpClient, HttpHeaders, HttpParams } from '@angular/common/http';
import { firstValueFrom } from 'rxjs';
import { ENV_SERVICES } from '../../core/config/environment.token';
import { environment } from '../../../environments/environment';
import { tokenStore } from '../../core/auth/token.store';
import { SafeStorageService } from '../../core/platform/safe-storage.service';

export interface ActivityProgress {
  id: string;
  user_ref: string;
  activity_id: string;
  progress_ratio: number;
  artifacts: Record<string, unknown>;
  notes: string | null;
  updated_at: string;
}

export interface CourseActivity {
  id: string;
  level_id: string;
  course_id: string | null;
  topic: string | null;
  title: string;
  kind: string;
  instructions: string;
  content_markdown: string | null;
  estimated_minutes: number;
  metadata: Record<string, unknown>;
  created_at: string;
  my_progress: ActivityProgress | null;
}

export interface SaveActivityProgressPayload {
  progress_ratio: number;
  notes?: string | null;
  artifacts?: Record<string, unknown>;
}

export interface ProgressSummary {
  user_ref: string;
  learning_topic: string | null;
  points: number;
  modules_completed: number;
  levels_completed: number;
  activities_completed: number;
  activities_in_progress: number;
  average_activity_progress: number;
  tier_name: string;
  degraded_services: string[];
}

export interface AchievementItem {
  level: number;
  title: string;
  required_points: number;
  unlocked: boolean;
  badge_code: string | null;
  certificate_issued: boolean;
  certificate_code: string | null;
}

export interface AchievementsResponse {
  points: number;
  achievements: AchievementItem[];
  degraded_services: string[];
}

@Injectable({ providedIn: 'root' })
export class ActivitiesApi {
  private readonly http = inject(HttpClient);
  private readonly storage = inject(SafeStorageService);
  private readonly services =
    inject(ENV_SERVICES, { optional: true }) ?? environment.services;

  private readonly BASE = `${this.services.activities}/api/v1/activities`;

  private headers(): HttpHeaders {
    const token = tokenStore().accessToken() || this.storage.getLocal('token');
    let headers = new HttpHeaders({
      'Content-Type': 'application/json',
      Accept: 'application/json',
    });
    if (token) headers = headers.set('Authorization', `Bearer ${token}`);
    return headers;
  }

  async listByCourse(courseId: string, limit = 100): Promise<CourseActivity[]> {
    const params = new HttpParams()
      .set('course_id', courseId)
      .set('limit', String(limit));
    return firstValueFrom(
      this.http.get<CourseActivity[]>(`${this.BASE}/`, {
        headers: this.headers(),
        params,
      })
    );
  }

  async listByLevel(levelId: string): Promise<CourseActivity[]> {
    const params = new HttpParams().set('level_id', levelId);
    return firstValueFrom(
      this.http.get<CourseActivity[]>(`${this.BASE}/`, {
        headers: this.headers(),
        params,
      })
    );
  }

  async getProgress(activityId: string): Promise<ActivityProgress | null> {
    return firstValueFrom(
      this.http.get<ActivityProgress | null>(`${this.BASE}/${activityId}/progress`, {
        headers: this.headers(),
      })
    );
  }

  async saveProgress(
    activityId: string,
    payload: SaveActivityProgressPayload
  ): Promise<ActivityProgress> {
    return firstValueFrom(
      this.http.post<ActivityProgress>(
        `${this.BASE}/${activityId}/progress`,
        {
          progress_ratio: payload.progress_ratio,
          notes: payload.notes ?? null,
          artifacts: payload.artifacts ?? {},
        },
        { headers: this.headers() }
      )
    );
  }

  async getProgressSummary(): Promise<ProgressSummary> {
    return firstValueFrom(
      this.http.get<ProgressSummary>(`${this.BASE}/progress-summary`, {
        headers: this.headers(),
      })
    );
  }

  async getAchievements(): Promise<AchievementsResponse> {
    return firstValueFrom(
      this.http.get<AchievementsResponse>(`${this.BASE}/achievements`, {
        headers: this.headers(),
      })
    );
  }
}
