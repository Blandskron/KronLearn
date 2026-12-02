import { ChangeDetectionStrategy, Component, computed, input } from '@angular/core';

type LessonBlock =
  | { kind: 'heading'; level: 1 | 2 | 3; text: string }
  | { kind: 'code'; lang: string; text: string }
  | { kind: 'math'; formula: string }
  | { kind: 'callout'; text: string }
  | { kind: 'table'; headers: string[]; rows: string[][] }
  | { kind: 'list'; items: string[] }
  | { kind: 'paragraph'; text: string };

/**
 * Renderizador académico multidisciplinario seguro (Content-First):
 * Parsea Markdown estructural, fórmulas, callouts y tablas en nodos tipados sin innerHTML ni bypassSecurityTrustHtml.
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
            <pre class="kl-lesson__code" [attr.data-lang]="block.lang || null"><code>{{ block.text }}</code></pre>
          }
          @case ('math') {
            <figure class="kl-lesson__math" role="math" [attr.aria-label]="block.formula">
              <code>{{ block.formula }}</code>
            </figure>
          }
          @case ('callout') {
            <aside class="kl-lesson__callout">{{ block.text }}</aside>
          }
          @case ('table') {
            <div class="kl-lesson__table-wrap">
              <table class="kl-lesson__table">
                <thead>
                  <tr>
                    @for (h of block.headers; track $index) {
                      <th scope="col">{{ h }}</th>
                    }
                  </tr>
                </thead>
                <tbody>
                  @for (row of block.rows; track $index) {
                    <tr>
                      @for (cell of row; track $index) {
                        <td>{{ cell }}</td>
                      }
                    </tr>
                  }
                </tbody>
              </table>
            </div>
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
    .kl-lesson__code,
    .kl-lesson__math {
      margin: 0;
      padding: var(--space-4);
      border-radius: var(--radius-md);
      background: var(--bg-surface-elevated);
      border: 1px solid var(--border-subtle);
      overflow-x: auto;
      font-family: var(--font-mono);
      font-size: 0.9rem;
      line-height: 1.5;
    }
    .kl-lesson__math {
      text-align: center;
      border-left: 3px solid var(--accent-ai);
    }
    .kl-lesson__callout {
      padding: var(--space-3) var(--space-4);
      border-radius: var(--radius-md);
      background: var(--bg-surface-elevated);
      border-left: 4px solid var(--accent-primary);
      color: var(--text-secondary);
      font-family: var(--font-sans);
    }
    .kl-lesson__table-wrap { overflow-x: auto; }
    .kl-lesson__table {
      width: 100%;
      border-collapse: collapse;
      font-family: var(--font-sans);
      font-size: 0.92rem;
    }
    .kl-lesson__table th,
    .kl-lesson__table td {
      padding: var(--space-2) var(--space-3);
      border: 1px solid var(--border-subtle);
      text-align: left;
    }
    .kl-lesson__table th {
      background: var(--bg-surface-elevated);
      font-weight: 700;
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
      if (line.trim() === '$$') {
        const mathLines: string[] = [];
        i++;
        while (i < lines.length && lines[i].trim() !== '$$') {
          mathLines.push(lines[i].trim());
          i++;
        }
        result.push({ kind: 'math', formula: mathLines.join(' ') });
        i++;
        continue;
      }
      if (line.trim().startsWith('> ')) {
        const calloutLines: string[] = [];
        while (i < lines.length && lines[i].trim().startsWith('> ')) {
          calloutLines.push(lines[i].trim().slice(2).trim());
          i++;
        }
        result.push({ kind: 'callout', text: calloutLines.join(' ') });
        continue;
      }
      if (line.trim().startsWith('|') && i + 1 < lines.length && lines[i + 1].includes('---')) {
        const parseCells = (row: string) =>
          row.trim().replace(/^\|/, '').replace(/\|$/, '').split('|').map((c) => c.trim());
        const headers = parseCells(line);
        i += 2;
        const rows: string[][] = [];
        while (i < lines.length && lines[i].trim().startsWith('|')) {
          rows.push(parseCells(lines[i]));
          i++;
        }
        result.push({ kind: 'table', headers, rows });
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
