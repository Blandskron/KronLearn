import { ChangeDetectionStrategy, Component, input, output } from '@angular/core';

export interface LearningPathNode {
  id: string;
  order: number;
  title: string;
  status: 'completed' | 'current' | 'locked';
  score?: number | null;
}

@Component({
  selector: 'kl-learning-path',
  standalone: true,
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <nav class="kl-path" [attr.aria-label]="ariaLabel()">
      <ol class="kl-path__list">
        @for (node of nodes(); track node.id) {
          <li class="kl-path__item" [class]="'kl-path__item kl-path__item--' + node.status">
            <button
              type="button"
              class="kl-path__node"
              [disabled]="node.status === 'locked'"
              [attr.aria-current]="node.status === 'current' ? 'step' : null"
              (click)="nodeSelected.emit(node)"
            >
              <span class="kl-path__index">{{ node.order }}</span>
              <span class="kl-path__body">
                <strong class="kl-path__title">{{ node.title }}</strong>
                <span class="kl-path__meta">
                  @if (node.status === 'completed') { Completado }
                  @else if (node.status === 'current') { Disponible }
                  @else { Bloqueado }
                  @if (node.score !== undefined && node.score !== null) { · {{ node.score }}% }
                </span>
              </span>
            </button>
          </li>
        }
      </ol>
    </nav>
  `,
  styles: [`
    .kl-path__list { list-style: none; padding: 0; margin: 0; display: grid; gap: var(--space-3); }
    .kl-path__node {
      width: 100%; display: flex; align-items: center; gap: var(--space-4);
      padding: var(--space-4); border-radius: var(--radius-lg); text-align: left;
      background: var(--bg-surface); color: var(--text-primary);
      border: 1px solid var(--border-subtle); cursor: pointer;
      transition: transform var(--transition-fast), border-color var(--transition-fast);
    }
    .kl-path__node:hover:not(:disabled) { transform: translateY(-1px); border-color: var(--accent-primary); }
    .kl-path__node:focus-visible { outline: none; box-shadow: var(--focus-ring); }
    .kl-path__node:disabled { opacity: 0.55; cursor: not-allowed; }
    .kl-path__index {
      width: 36px; height: 36px; border-radius: var(--radius-full);
      display: inline-flex; align-items: center; justify-content: center;
      font-weight: 800; background: var(--bg-surface-elevated); color: var(--text-primary);
      flex-shrink: 0;
    }
    .kl-path__item--completed .kl-path__index { background: var(--status-success); color: #ffffff; }
    .kl-path__item--current .kl-path__index { background: var(--brand-gradient); color: #ffffff; }
    .kl-path__body { display: flex; flex-direction: column; gap: 2px; }
    .kl-path__title { font-family: var(--font-display); font-size: var(--kl-text-base); }
    .kl-path__meta { font-size: var(--kl-text-xs); color: var(--text-muted); }
  `],
})
export class KlLearningPathComponent {
  readonly nodes = input.required<LearningPathNode[]>();
  readonly ariaLabel = input<string>('Ruta de aprendizaje');
  readonly nodeSelected = output<LearningPathNode>();
}
