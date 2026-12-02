import { TestBed } from '@angular/core/testing';
import { KlIconComponent } from './kl-icon.component';

describe('KlIconComponent', () => {
  it('sanitizes icon name and builds safe asset path without innerHTML', () => {
    const fixture = TestBed.createComponent(KlIconComponent);
    fixture.componentRef.setInput('name', '../kroni-welcome');
    fixture.componentRef.setInput('category', 'mascot');
    fixture.componentRef.setInput('decorative', false);
    fixture.componentRef.setInput('label', 'Mascota Kroni');
    fixture.detectChanges();

    const img: HTMLImageElement = fixture.nativeElement.querySelector('img');
    expect(img.getAttribute('src')).toBe('/assets/mascot/kroni-welcome.svg');
    expect(img.getAttribute('alt')).toBe('Mascota Kroni');
    expect(img.getAttribute('aria-hidden')).toBeNull();
  });
});
