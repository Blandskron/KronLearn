import { TestBed } from '@angular/core/testing';
import { KlLearningPathComponent, LearningPathNode } from './kl-learning-path.component';

describe('KlLearningPathComponent', () => {
  it('renders accessible ordered steps, disables locked nodes, and emits clicks on active nodes', () => {
    const fixture = TestBed.createComponent(KlLearningPathComponent);
    const nodes: LearningPathNode[] = [
      { id: '1', order: 1, title: 'Fundamentos', status: 'completed', score: 95 },
      { id: '2', order: 2, title: 'Práctica', status: 'current' },
      { id: '3', order: 3, title: 'Proyecto', status: 'locked' },
    ];
    fixture.componentRef.setInput('nodes', nodes);
    const emitted: LearningPathNode[] = [];
    fixture.componentInstance.nodeSelected.subscribe((n) => emitted.push(n));
    fixture.detectChanges();

    const buttons: NodeListOf<HTMLButtonElement> = fixture.nativeElement.querySelectorAll('button');
    expect(buttons.length).toBe(3);
    expect(buttons[1].getAttribute('aria-current')).toBe('step');
    expect(buttons[2].disabled).toBe(true);

    buttons[1].click();
    expect(emitted.length).toBe(1);
    expect(emitted[0].id).toBe('2');
  });
});
