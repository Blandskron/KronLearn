import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { LandingPage } from './landing.page';

describe('LandingPage', () => {
  it('renders hero, Kroni mascot, topic explorer, AI transparency, and interactive FAQ', () => {
    TestBed.configureTestingModule({
      imports: [LandingPage],
      providers: [provideRouter([])],
    });
    const fixture = TestBed.createComponent(LandingPage);
    fixture.detectChanges();

    const el: HTMLElement = fixture.nativeElement;
    expect(el.querySelector('h1')?.textContent).toContain('Aprende cualquier disciplina');
    expect(el.querySelector('img[src="/assets/mascot/kroni-welcome.svg"]')).toBeTruthy();
    expect(el.querySelector('#transparencia-ia')).toBeTruthy();

    const tabs = el.querySelectorAll<HTMLButtonElement>('[role="tab"]');
    expect(tabs.length).toBe(3);
    tabs[2].click();
    fixture.detectChanges();
    expect(fixture.componentInstance.selectedIdx()).toBe(2);

    const faqBtns = el.querySelectorAll<HTMLButtonElement>('.kl-faq-trigger');
    expect(faqBtns.length).toBe(3);
    faqBtns[1].click();
    fixture.detectChanges();
    expect(fixture.componentInstance.openFaq()).toBe(1);
  });
});
