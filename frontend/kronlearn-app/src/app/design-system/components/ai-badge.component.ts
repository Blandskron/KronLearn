import { ChangeDetectionStrategy, Component, input } from '@angular/core';
import { BadgeComponent } from './badge.component';

@Component({
  selector: 'kl-ai-badge',
  standalone: true,
  imports: [BadgeComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <kl-badge tone="violet" [title]="tooltip()">
      <span>IA Adaptativa</span>
      @if (humanReviewAvailable()) {
        <span>· Revisión humana disponible</span>
      }
    </kl-badge>
  `,
})
export class AiDisclosureBadgeComponent {
  readonly humanReviewAvailable = input<boolean>(false);
  readonly tooltip = input<string>(
    'Contenido o retroalimentación generada por inteligencia artificial (EU AI Act Art. 50).'
  );
}
