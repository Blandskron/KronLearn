import { TestBed } from '@angular/core/testing';
import { ProgressTrackerComponent } from './progress-tracker.component';

describe('ProgressTrackerComponent', () => {
  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [ProgressTrackerComponent],
    }).compileComponents();
  });

  it('calcula y limita el porcentaje de progreso entre 0 y 100', () => {
    const fixture = TestBed.createComponent(ProgressTrackerComponent);
    fixture.componentRef.setInput('label', 'Módulo 1');
    fixture.componentRef.setInput('completed', 150);
    fixture.componentRef.setInput('total', 100);
    fixture.detectChanges();

    const bar = (fixture.nativeElement as HTMLElement).querySelector('[role="progressbar"]');
    expect(bar?.getAttribute('aria-valuenow')).toBe('100');
  });
});
