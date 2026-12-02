import { TestBed } from '@angular/core/testing';
import { LessonRendererComponent } from './lesson-renderer.component';

describe('LessonRendererComponent', () => {
  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [LessonRendererComponent],
    }).compileComponents();
  });

  it('renderiza bloques académicos y escapa HTML peligroso sin ejecutar XSS', () => {
    const fixture = TestBed.createComponent(LessonRendererComponent);
    fixture.componentRef.setInput(
      'markdown',
      '# Título\n\n<script>alert(1)</script><img src=x onerror=alert(1)>\n\n- Punto 1'
    );
    fixture.detectChanges();

    const el = fixture.nativeElement as HTMLElement;
    expect(el.querySelector('script')).toBeNull();
    expect(el.querySelector('img')).toBeNull();
    expect(el.querySelector('h1')?.textContent).toContain('Título');
    expect(el.querySelector('li')?.textContent).toContain('Punto 1');
  });
});
