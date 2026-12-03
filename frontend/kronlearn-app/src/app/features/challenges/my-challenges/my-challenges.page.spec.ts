import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { of } from 'rxjs';
import { UserStore } from '../../../core/state/user.store';
import { ToastService } from '../../../shared/services/toast.service';
import { ChallengeOut, ChallengesApi } from '../challenges.api';
import { MyChallengesPage } from './my-challenges.page';

describe('MyChallengesPage', () => {
  const sampleChallenges: ChallengeOut[] = [
    {
      id: 'ch-received',
      challenger_ref: 'other-user',
      challenged_ref: 'u1',
      topic: 'Finanzas Personales',
      status: 'sent',
      message: '¿Listo?',
      created_at: '2026-12-03T12:00:00Z',
      updated_at: '2026-12-03T12:00:00Z',
    },
    {
      id: 'ch-sent',
      challenger_ref: 'u1',
      challenged_ref: 'other-user',
      topic: 'Algoritmos',
      status: 'sent',
      created_at: '2026-12-03T12:05:00Z',
      updated_at: '2026-12-03T12:05:00Z',
    },
  ];

  let weeklyLeagueCalls: number[];

  beforeEach(async () => {
    weeklyLeagueCalls = [];
    const mockApi: Partial<ChallengesApi> = {
      mine: () => of(sampleChallenges),
      available: () => of({ topic: 'Inteligencia Artificial', courses: [] }),
      weeklyLeague: (limit = 20) => {
        weeklyLeagueCalls.push(limit);
        return of([{ rank: 1, handle: 'anon:1', wins: 1, points: 100 }]);
      },
      updateStatus: () => of({ ...sampleChallenges[0], status: 'accepted' }),
      send: () => of(sampleChallenges[0]),
      submitScore: () =>
        of({
          challenge_id: 'ch-received',
          status: 'accepted',
          scores: { 'anon:1': 80 },
          winner_handle: null,
          is_tie: false,
        }),
    };

    const mockToast: Partial<ToastService> = {
      success: () => {},
      error: () => {},
      info: () => {},
    };

    await TestBed.configureTestingModule({
      imports: [MyChallengesPage],
      providers: [
        provideRouter([]),
        { provide: ChallengesApi, useValue: mockApi },
        { provide: ToastService, useValue: mockToast },
      ],
    }).compileComponents();

    const userStore = TestBed.inject(UserStore);
    userStore.setUser({
      id: 'u1' as unknown as number,
      username: 'u1',
      email: 'u1@test.local',
      is_active: true,
      groups: [],
    });
  });

  it('shows Accept/Reject only for received challenges and Cancel only for sent challenges', () => {
    const fixture = TestBed.createComponent(MyChallengesPage);
    fixture.detectChanges();

    const el: HTMLElement = fixture.nativeElement;
    const cards = el.querySelectorAll('.challenge-card');
    expect(cards.length).toBe(2);

    // Primera tarjeta: recibida por u1 -> Aceptar y Rechazar, sin Cancelar
    expect(cards[0].textContent).toContain('Aceptar');
    expect(cards[0].textContent).toContain('Rechazar');
    expect(cards[0].textContent).not.toContain('Cancelar');

    // Segunda tarjeta: enviada por u1 -> Cancelar, sin Aceptar (evita trampa 403)
    expect(cards[1].textContent).toContain('Cancelar');
    expect(cards[1].textContent).not.toContain('Aceptar');
  });

  it('loads weekly league when switching to league tab', () => {
    const fixture = TestBed.createComponent(MyChallengesPage);
    fixture.detectChanges();

    fixture.componentInstance.selectTab('league');
    fixture.detectChanges();

    expect(weeklyLeagueCalls).toEqual([20]);
    expect(fixture.nativeElement.textContent).toContain('anon:1');
  });
});
