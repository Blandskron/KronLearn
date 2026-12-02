import { TestBed } from '@angular/core/testing';
import { LessonRendererComponent } from './lesson-renderer.component';

describe('LessonRendererComponent', () => {
  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [LessonRendererComponent],
    }).compileComponents();
  });

  it('renderiza bloques académicos, fórmulas, callouts y tablas escapando XSS', () => {
    const fixture = TestBed.createComponent(LessonRendererComponent);
    fixture.componentRef.setInput(
      'markdown',
      [
        '# Física Clásica',
        '',
        '<script>alert(1)</script><img src=x onerror=alert(1)>',
        '',
        '$$',
        'F = m * a',
        '$$',
        '',
        '> Nota: La segunda ley relaciona fuerza y aceleración.',
        '',
        '| Magnitud | Unidad |',
        '| --- | --- |',
        '| Fuerza | Newton (N) |',
        '',
        '- Punto 1',
      ].join('\n')
    );
    fixture.detectChanges();

    const el = fixture.nativeElement as HTMLElement;
    expect(el.querySelector('script')).toBeNull();
    expect(el.querySelector('img')).toBeNull();
    expect(el.querySelector('h1')?.textContent).toContain('Física Clásica');
    expect(el.querySelector('[role="math"]')?.textContent).toContain('F = m * a');
    expect(el.querySelector('aside')?.textContent).toContain('segunda ley');
    expect(el.querySelector('th')?.textContent).toContain('Magnitud');
    expect(el.querySelector('td')?.textContent).toContain('Fuerza');
    expect(el.querySelector('li')?.textContent).toContain('Punto 1');
  });
});
