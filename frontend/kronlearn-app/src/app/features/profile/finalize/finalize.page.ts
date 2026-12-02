import { ChangeDetectionStrategy, Component, OnInit, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { Router } from '@angular/router';
import { SafeStorageService } from '../../../core/platform/safe-storage.service';
import { BadgeComponent, BentoCardComponent, KlAuthLayoutComponent, KlIconComponent } from '../../../design-system';

interface FinalizeFeedbackView {
  diagnostic_summary: string;
  recommended_starting_focus: string[];
}

interface FinalizeProfileView {
  target_topic: string;
  prior_knowledge_level: string;
  pace: string;
  language: string;
}

@Component({
  standalone: true,
  selector: 'app-profile-finalize',
  imports: [CommonModule, KlAuthLayoutComponent, BentoCardComponent, BadgeComponent, KlIconComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './finalize.page.html',
  styleUrls: ['./finalize.page.css'],
})
export class FinalizePage implements OnInit {
  private readonly router = inject(Router);
  private readonly storage = inject(SafeStorageService);

  readonly feedback = signal<FinalizeFeedbackView>({
    diagnostic_summary: 'Tu diagnóstico inicial fue registrado correctamente.',
    recommended_starting_focus: [],
  });
  readonly profile = signal<FinalizeProfileView>({
    target_topic: 'Aprendizaje Personalizado',
    prior_knowledge_level: 'beginner',
    pace: 'moderate',
    language: 'es',
  });

  ngOnInit(): void {
    const rawFeedback = this.storage.getJson<Record<string, unknown> | string>('feedback');
    if (typeof rawFeedback === 'string' && rawFeedback.trim()) {
      this.feedback.set({ diagnostic_summary: rawFeedback, recommended_starting_focus: [] });
    } else if (rawFeedback && typeof rawFeedback === 'object') {
      const legacy = rawFeedback['legacy'] as { summary?: { perfil?: string } } | undefined;
      const summary =
        (typeof rawFeedback['diagnostic_summary'] === 'string' && rawFeedback['diagnostic_summary']) ||
        legacy?.summary?.perfil ||
        'Tu diagnóstico inicial fue registrado correctamente.';
      const focus = Array.isArray(rawFeedback['recommended_starting_focus'])
        ? rawFeedback['recommended_starting_focus'].map((item) => String(item))
        : [];
      this.feedback.set({ diagnostic_summary: summary, recommended_starting_focus: focus });
    }

    const rawProfile = this.storage.getJson<Record<string, unknown>>('profile');
    if (rawProfile) {
      this.profile.set({
        target_topic: String(rawProfile['target_topic'] || 'Aprendizaje Personalizado'),
        prior_knowledge_level: String(rawProfile['prior_knowledge_level'] || 'beginner'),
        pace: String(rawProfile['pace'] || 'moderate'),
        language: String(rawProfile['language'] || 'es'),
      });
    }
  }

  startJourney(): void {
    void this.router.navigate(['/cursos/list']);
  }

  goToDashboard(): void {
    void this.router.navigateByUrl('/dashboard');
  }
}
