import { TestBed } from '@angular/core/testing';
import { ActivatedRoute, convertToParamMap, provideRouter } from '@angular/router';
import { vi } from 'vitest';
import { AuthService } from '../../../core/auth/auth.service';
import { RegisterPage } from './register.page';

describe('RegisterPage (redirección en 1 clic sin doble paso)', () => {
  function setup(query: Record<string, string> = {}, registerImpl = vi.fn().mockResolvedValue(undefined)) {
    const authSpy = {
      registerWithKroniam: registerImpl,
    };

    TestBed.resetTestingModule();
    TestBed.configureTestingModule({
      imports: [RegisterPage],
      providers: [
        provideRouter([]),
        { provide: AuthService, useValue: authSpy },
        {
          provide: ActivatedRoute,
          useValue: { snapshot: { queryParamMap: convertToParamMap(query) } },
        },
      ],
    });

    return { fixture: TestBed.createComponent(RegisterPage), authSpy };
  }

  it('inicia el registro automáticamente al entrar a /register sin doble clic', async () => {
    const { fixture, authSpy } = setup();
    fixture.detectChanges();
    await fixture.whenStable();

    expect(authSpy.registerWithKroniam).toHaveBeenCalledWith('/dashboard');
  });

  it('no redirige automáticamente con ?manual=1 y oculta menciones a KronIAM', async () => {
    const { fixture, authSpy } = setup({ manual: '1' });
    fixture.detectChanges();
    await fixture.whenStable();
    fixture.detectChanges();

    expect(authSpy.registerWithKroniam).not.toHaveBeenCalled();
    expect(fixture.nativeElement.textContent).toContain('Crear cuenta');
    expect(fixture.nativeElement.textContent).not.toContain('KronIAM');
  });
});
