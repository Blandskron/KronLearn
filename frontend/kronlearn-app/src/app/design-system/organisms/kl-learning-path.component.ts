import { ChangeDetectionStrategy, Component, input, output } from '@angular/core';

export interface LearningPathNode {
  id: string;
  order: number;
  title: string;
  status: 'completed' | 'current' | 'locked';
  score?: number | null;
}

/**
 * Ruta de aprendizaje en zigzag: nodos circulares 3D (completado, actual, bloqueado)
 * con su título siempre visible. La posición lateral es puramente visual: el orden
 * del DOM y la lectura con lector de pantalla siguen la lista ordenada.
 */
@Component({
  selector: 'kl-learning-path',
  standalone: true,
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <nav class="kl-path" [attr.aria-label]="ariaLabel()">
      <ol class="kl-path__list">
        @for (node of nodes(); track node.id; let i = $index) {
          <li
            [class]="'kl-path__item kl-path__item--' + node.status"
            [style.--kl-path-offset]="offsetFor(i)"
          >
            <button
              type="button"
              class="kl-path__node"
              [disabled]="node.status === 'locked'"
              [attr.aria-current]="node.status === 'current' ? 'step' : null"
              (click)="nodeSelected.emit(node)"
            >
              <span class="kl-path__bubble" aria-hidden="true">
                @if (node.status === 'completed') {
                  <svg viewBox="0 0 24 24" width="30" height="30" fill="none" stroke="currentColor" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12.5l4.5 4.5L19 7.5" /></svg>
                } @else if (node.status === 'locked') {
                  <svg viewBox="0 0 24 24" width="26" height="26" fill="currentColor"><path d="M7 10V8a5 5 0 0 1 10 0v2h.5A1.5 1.5 0 0 1 19 11.5v8a1.5 1.5 0 0 1-1.5 1.5h-11A1.5 1.5 0 0 1 5 19.5v-8A1.5 1.5 0 0 1 6.5 10H7zm2 0h6V8a3 3 0 0 0-6 0v2z" /></svg>
                } @else {
                  <svg viewBox="0 0 24 24" width="30" height="30" fill="currentColor"><path d="M12 2.5l2.9 6 6.6.9-4.8 4.6 1.2 6.5L12 17.4l-5.9 3.1 1.2-6.5-4.8-4.6 6.6-.9z" /></svg>
                }
              </span>
              @if (node.status === 'current') {
                <span class="kl-path__start" aria-hidden="true">Empezar</span>
              }
              <span class="kl-path__body">
                <span class="kl-path__index">Lección {{ node.order }}</span>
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
    .kl-path__list {
      list-style: none;
      padding: var(--space-4) 0;
      margin: 0;
      display: grid;
      gap: var(--space-6);
      justify-items: center;
    }
    .kl-path__item {
      --_bg: var(--bg-surface-elevated);
      --_fg: var(--text-muted);
      --_lip: var(--border-default);
      width: min(100%, 360px);
      transform: translateX(var(--kl-path-offset, 0));
    }
    .kl-path__item--completed { --_bg: var(--kl-yellow-400); --_fg: var(--kl-ink-900); --_lip: var(--kl-yellow-500); }
    .kl-path__item--current { --_bg: var(--accent-brand); --_fg: var(--kl-ink-900); --_lip: var(--accent-brand-lip); }
    .kl-path__node {
      position: relative;
      width: 100%;
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: var(--space-3);
      padding: 0;
      background: none;
      border: 0;
      color: var(--text-primary);
      cursor: pointer;
      text-align: center;
      box-shadow: none;
    }
    .kl-path__node:disabled { cursor: not-allowed; }
    .kl-path__node:focus-visible { outline: none; }
    .kl-path__node:focus-visible .kl-path__bubble { box-shadow: 0 6px 0 var(--_lip), var(--focus-ring); }
    .kl-path__bubble {
      width: 76px;
      height: 70px;
      border-radius: 50%;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      background: var(--_bg);
      color: var(--_fg);
      box-shadow: 0 6px 0 var(--_lip);
      transition: transform var(--transition-fast), box-shadow var(--transition-fast);
    }
    .kl-path__node:not(:disabled):hover .kl-path__bubble { filter: brightness(1.05); }
    .kl-path__node:not(:disabled):active .kl-path__bubble { transform: translateY(6px); box-shadow: 0 0 0 var(--_lip); }
    .kl-path__item--current .kl-path__bubble {
      outline: 6px solid var(--tint-primary);
      outline-offset: 4px;
      animation: kl-path-pulse 2.4s var(--ease-standard) infinite;
    }
    .kl-path__start {
      position: absolute;
      top: -40px;
      padding: 6px 14px;
      border-radius: var(--radius-md);
      border: 2px solid var(--border-subtle);
      background: var(--bg-surface);
      color: var(--accent-primary);
      font-weight: var(--kl-weight-black);
      font-size: var(--kl-text-xs);
      letter-spacing: 0.06em;
      text-transform: uppercase;
      animation: kl-path-bob 1.8s ease-in-out infinite;
    }
    .kl-path__start::after {
      content: '';
      position: absolute;
      left: 50%;
      bottom: -8px;
      width: 12px;
      height: 12px;
      background: var(--bg-surface);
      border-right: 2px solid var(--border-subtle);
      border-bottom: 2px solid var(--border-subtle);
      transform: translateX(-50%) rotate(45deg);
    }
    .kl-path__body { display: flex; flex-direction: column; gap: 2px; align-items: center; }
    .kl-path__index {
      font-size: var(--kl-text-xs);
      font-weight: var(--kl-weight-heavy);
      color: var(--text-muted);
      text-transform: uppercase;
      letter-spacing: 0.06em;
    }
    .kl-path__title { font-family: var(--font-display); font-size: var(--kl-text-base); font-weight: var(--kl-weight-heavy); }
    .kl-path__meta { font-size: var(--kl-text-xs); color: var(--text-muted); font-weight: var(--kl-weight-bold); }
    .kl-path__item--locked .kl-path__title { color: var(--text-secondary); }
    @keyframes kl-path-pulse {
      0%, 100% { outline-color: var(--tint-primary); }
      50% { outline-color: transparent; }
    }
    @keyframes kl-path-bob {
      0%, 100% { transform: translateY(0); }
      50% { transform: translateY(-4px); }
    }
    @media (max-width: 480px) {
      .kl-path__item { transform: none; }
    }
  `],
})
export class KlLearningPathComponent {
  readonly nodes = input.required<LearningPathNode[]>();
  readonly ariaLabel = input<string>('Ruta de aprendizaje');
  readonly nodeSelected = output<LearningPathNode>();

  private static readonly OFFSETS = ['0px', '-56px', '-84px', '-56px', '0px', '56px', '84px', '56px'];

  offsetFor(index: number): string {
    return KlLearningPathComponent.OFFSETS[index % KlLearningPathComponent.OFFSETS.length];
  }
}
