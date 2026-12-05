import { provideHttpClient } from '@angular/common/http';
import { TestBed } from '@angular/core/testing';
import { ActivatedRoute, Router, convertToParamMap, provideRouter } from '@angular/router';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { tokenStore } from '../../../core/auth/token.store';
import { ProfileStore } from '../../profile/profile.store';
import { CursosApi } from '../cursos.api';
import { PreguntasPage } from './preguntas.page';

async function setup(pendingRoute: string | null) {
  tokenStore().set({ accessToken: 'header.payload.sig', refreshToken: null });
  const cursosApi = { getPreguntas: vi.fn().mockResolvedValue([]) };
  await TestBed.configureTestingModule({
    imports: [PreguntasPage],
    providers: [
      provideHttpClient(),
      provideRouter([]),
      { provide: ActivatedRoute, useValue: { snapshot: { paramMap: convertToParamMap({ id: 'lvl-1' }) } } },
      { provide: CursosApi, useValue: cursosApi },
      { provide: ProfileStore, useValue: { pendingRoute: vi.fn().mockResolvedValue(pendingRoute) } },
    ],
  }).compileComponents();
  const navigate = vi.spyOn(TestBed.inject(Router), 'navigate').mockResolvedValue(true);
  const fixture = TestBed.createComponent(PreguntasPage);
  fixture.detectChanges();
  await fixture.whenStable();
  return { cursosApi, navigate };
}

describe('PreguntasPage · onboarding de perfil', () => {
  afterEach(() => tokenStore().set({ accessToken: null, refreshToken: null }));

  it('con el perfil diagnosticado carga las preguntas del nivel sin segmento', async () => {
    const { cursosApi, navigate } = await setup(null);
    expect(cursosApi.getPreguntas).toHaveBeenCalledWith('lvl-1');
    expect(navigate).not.toHaveBeenCalled();
  });

  it('con el diagnóstico pendiente lo retoma en vez de mostrar preguntas', async () => {
    const { cursosApi, navigate } = await setup('/profile/detect');
    expect(navigate).toHaveBeenCalledWith(['/profile/detect']);
    expect(cursosApi.getPreguntas).not.toHaveBeenCalled();
  });
});
