import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { firstValueFrom } from 'rxjs';
import { BentoCardComponent } from '../../../design-system';
import {
  ApproveLevelDecision,
  ApproveLevelResponse,
  CurriculumApi,
} from '../curriculum.api';

@Component({
  standalone: true,
  selector: 'app-curriculum-approve-level',
  imports: [FormsModule, BentoCardComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './approve-level.page.html',
  styleUrls: ['./approve-level.page.css'],
})
export class ApproveLevelPage {
  private readonly api = inject(CurriculumApi);

  levelId = '';
  userRef = '';
  decision: ApproveLevelDecision = 'approved';
  reviewerNote = '';
  title = 'Nivel';
  readonly loading = signal(false);
  readonly error = signal<string | null>(null);
  readonly resp = signal<ApproveLevelResponse | null>(null);

  async go(): Promise<void> {
    const id = this.levelId.trim();
    const ref = this.userRef.trim();
    if (!id || !ref || this.loading()) return;

    this.loading.set(true);
    this.error.set(null);
    try {
      const result = await firstValueFrom(
        this.api.approveLevel(id, {
          user_ref: ref,
          decision: this.decision,
          reviewer_note: this.reviewerNote.trim() || null,
          title: this.title.trim() || 'Nivel',
        })
      );
      this.resp.set(result);
    } catch {
      this.error.set('No se pudo registrar el dictamen. Verifica permisos y datos ingresados.');
    } finally {
      this.loading.set(false);
    }
  }
}
