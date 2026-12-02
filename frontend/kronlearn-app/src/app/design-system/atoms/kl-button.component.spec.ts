import { TestBed } from '@angular/core/testing';
import { KlButtonComponent } from './kl-button.component';

describe('KlButtonComponent', () => {
  it('defaults to type="button" and exposes aria-busy when loading', () => {
    const fixture = TestBed.createComponent(KlButtonComponent);
    fixture.detectChanges();
    const btn: HTMLButtonElement = fixture.nativeElement.querySelector('button');
    expect(btn.getAttribute('type')).toBe('button');
    expect(btn.disabled).toBe(false);

    fixture.componentRef.setInput('loading', true);
    fixture.detectChanges();
    expect(btn.disabled).toBe(true);
    expect(btn.getAttribute('aria-busy')).toBe('true');
  });
});
