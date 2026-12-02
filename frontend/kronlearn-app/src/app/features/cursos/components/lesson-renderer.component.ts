import { ChangeDetectionStrategy, Component, computed, input } from '@angular/core';

type LessonBlock =
  | { kind: 'heading'; level: 1 | 2 | 3; text: string }
  | { kind: 'code'; lang: string; text: string }
  | { kind: 'list'; items: string[] }
  | { kind: 'paragraph'; text: string };

/**
 * Renderizador académico seguro (Content-First):
 * Parsea Markdown estructural en nodos tipados sin usar innerHTML ni bypassSecurityTrustHtml.
 */
@Component({
  selector: 'kl-lesson-renderer',
  standalone: true,
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <article class="kl-lesson">
      @for (block of blocks(); track $index) {
        @switch (block.kind) {
          @case ('heading') {
            @if (block.level === 1) {
              <h1 class="kl-lesson__h1">{{ block.text }}</h1>
            } @else if (block.level === 2) {
              <h2 class="kl-lesson__h2">{{ block.text }}</h2>
            } @else {
              <h3 class="kl-lesson__h3">{{ block.text }}</h3>
            }
          }
          @case ('code') {
            <pre class="kl-lesson__code"><code>{{ block.text }}</code></pre>
          }
          @case ('list') {
            <ul class="kl-lesson__list">
              @for (item of block.items; track $index) {
                <li>{{ item }}</li>
              }
            </ul>
          }
          @case ('paragraph') {
            <p class="kl-lesson__p">{{ block.text }}</p>
          }
        }
      }
    </article>
  `,
  styles: [`
    .kl-lesson {
      font-family: var(--font-academic);
      color: var(--text-primary);
      display: grid;
      gap: var(--space-4);
      line-height: 1.75;
      font-size: 1.05rem;
    }
    .kl-lesson__h1, .kl-lesson__h2, .kl-lesson__h3 {
      font-family: var(--font-display);
      margin: var(--space-2) 0 0;
    }
    .kl-lesson__p { margin: 0; color: var(--text-primary); }
    .kl-lesson__list {
      margin: 0;
      padding-left: var(--space-6);
      display: grid;
      gap: var(--space-2);
    }
    .kl-lesson__code {
      margin: 0;
      padding: var(--space-4);
      border-radius: var(--radius-md);
      background: var(--kron-midnight);
      border: 1px solid var(--border-subtle);
      overflow-x: auto;
      font-size: 0.88rem;
      line-height: 1.5;
    }
  `],
})
export class LessonRendererComponent {
  readonly markdown = input<string>('');

  readonly blocks = computed<LessonBlock[]>(() => {
    const raw = (this.markdown() || '').replace(/\r\n/g, '\n');
    if (!raw.trim()) return [];
    const lines = raw.split('\n');
    const result: LessonBlock[] = [];
    let i = 0;

    while (i < lines.length) {
      const line = lines[i];
      if (line.startsWith('```')) {
        const lang = line.slice(3).trim();
        const codeLines: string[] = [];
        i++;
        while (i < lines.length && !lines[i].startsWith('```')) {
          codeLines.push(lines[i]);
          i++;
        }
        result.push({ kind: 'code', lang, text: codeLines.join('\n') });
        i++;
        continue;
      }
      if (line.startsWith('### ')) {
        result.push({ kind: 'heading', level: 3, text: line.slice(4).trim() });
      } else if (line.startsWith('## ')) {
        result.push({ kind: 'heading', level: 2, text: line.slice(3).trim() });
      } else if (line.startsWith('# ')) {
        result.push({ kind: 'heading', level: 1, text: line.slice(2).trim() });
      } else if (line.trim().startsWith('- ')) {
        const items: string[] = [];
        while (i < lines.length && lines[i].trim().startsWith('- ')) {
          items.push(lines[i].trim().slice(2).trim());
          i++;
        }
        result.push({ kind: 'list', items });
        continue;
      } else if (line.trim()) {
        result.push({ kind: 'paragraph', text: line.trim() });
      }
      i++;
    }
    return result;
  });
}
