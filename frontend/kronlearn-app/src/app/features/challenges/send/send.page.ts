import {
  ChangeDetectionStrategy,
  Component,
  DestroyRef,
  inject,
  OnInit,
  signal,
} from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { FormsModule } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';
import { ToastService } from '../../../shared/services/toast.service';
import { AvailableChallengesOut, ChallengesApi } from '../challenges.api';

@Component({
  standalone: true,
  selector: 'app-send-challenge',
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [FormsModule, RouterLink],
  templateUrl: './send.page.html',
  styleUrls: ['./send.page.css'],
})
export class SendChallengePage implements OnInit {
  private readonly api = inject(ChallengesApi);
  private readonly toast = inject(ToastService);
  private readonly router = inject(Router);
  private readonly destroyRef = inject(DestroyRef);

  readonly available = signal<AvailableChallengesOut | null>(null);
  readonly loading = signal(false);
  readonly sending = signal(false);

  readonly challengedRef = signal('');
  readonly topic = signal('');
  readonly courseId = signal('');
  readonly message = signal('');

  ngOnInit(): void {
    this.loadAvailable();
  }

  loadAvailable(): void {
    this.loading.set(true);
    this.api
      .available()
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: (res) => {
          this.available.set(res);
          if (!this.topic().trim() && res?.topic) {
            this.topic.set(res.topic);
          }
          this.loading.set(false);
        },
        error: () => {
          this.loading.set(false);
        },
      });
  }

  send(): void {
    const target = this.challengedRef().trim();
    const cleanTopic = this.topic().trim();
    if (!target) {
      this.toast.error('Ingresa el identificador del usuario a desafiar.');
      return;
    }
    if (cleanTopic.length < 2) {
      this.toast.error('Ingresa una temática de al menos 2 caracteres.');
      return;
    }

    this.sending.set(true);
    this.api
      .send({
        challenged_ref: target,
        topic: cleanTopic,
        course_id: this.courseId() || null,
        message: this.message().trim() || null,
      })
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: () => {
          this.toast.success('Desafío enviado correctamente.');
          this.sending.set(false);
          this.challengedRef.set('');
          this.message.set('');
          this.courseId.set('');
          this.router.navigate(['/challenges/me']);
        },
        error: (err) => {
          this.toast.error(err?.error?.detail || 'No se pudo enviar el desafío.');
          this.sending.set(false);
        },
      });
  }
}
