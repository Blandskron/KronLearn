import { ChangeDetectionStrategy, Component, input } from '@angular/core';

export type KlStatTone = 'streak' | 'xp' | 'gems' | 'hearts' | 'neutral';

/**
 * Píldora de estadística (racha, XP, gemas, vidas): icono de color + valor en negrita.
 * El texto accesible lo aporta quien la usa (aria-label en el contenedor o texto visible).
 */
@Component({
  selector: 'kl-stat-pill',
  standalone: true,
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <span class="kl-stat" [attr.data-tone]="tone()">
      <span class="kl-stat__icon" aria-hidden="true">
        @switch (tone()) {
          @case ('streak') {
            <svg viewBox="0 0 24 24" width="22" height="22"><path fill="var(--kl-orange-500)" d="M12 2c1 3.5 5 5.6 5 11a5 5 0 0 1-10 0c0-2.4 1.1-4 2.4-5.2.2 1.7 1 2.7 2 3.2C11 8.3 11.3 5 12 2z"/><path fill="var(--kl-yellow-400)" d="M12 12.5c.6 1.6 2.4 2.4 2.4 4.6a2.4 2.4 0 0 1-4.8 0c0-1.5.9-2.7 2.4-4.6z"/></svg>
          }
          @case ('xp') {
            <svg viewBox="0 0 24 24" width="22" height="22"><path fill="var(--kl-yellow-400)" d="M13.5 2 5 13.5h6L10.5 22 19 10.5h-6z"/><path fill="var(--kl-yellow-500)" d="M13 10.5h6L10.5 22l1.2-8.5z" opacity=".55"/></svg>
          }
          @case ('gems') {
            <svg viewBox="0 0 24 24" width="22" height="22"><path fill="var(--kl-blue-500)" d="M7 3h10l4 6-9 12L3 9z"/><path fill="var(--kl-blue-300)" d="M7 3h10l-5 6zM3 9h18l-9 12z" opacity=".6"/></svg>
          }
          @case ('hearts') {
            <svg viewBox="0 0 24 24" width="22" height="22"><path fill="var(--kl-red-500)" d="M12 21s-8.5-5.2-8.5-11.3A4.7 4.7 0 0 1 12 6.6a4.7 4.7 0 0 1 8.5 3.1C20.5 15.8 12 21 12 21z"/></svg>
          }
          @default {
            <ng-content select="[pill-icon]" />
          }
        }
      </span>
      <span class="kl-stat__value"><ng-content /></span>
    </span>
  `,
  styles: [`
    :host { display: inline-flex; }
    .kl-stat {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 6px 12px 6px 8px;
      border-radius: var(--radius-md);
      font-weight: var(--kl-weight-black);
      font-size: var(--kl-text-sm);
      line-height: 1;
      color: var(--text-secondary);
    }
    .kl-stat[data-tone="streak"] { color: var(--status-energy-text); }
    .kl-stat[data-tone="xp"] { color: var(--status-warning-text); }
    .kl-stat[data-tone="gems"] { color: var(--accent-info); }
    .kl-stat[data-tone="hearts"] { color: var(--status-danger-text); }
    .kl-stat__icon { display: inline-flex; }
  `],
})
export class KlStatPillComponent {
  readonly tone = input<KlStatTone>('neutral');
}
