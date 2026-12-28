import { TestBed } from '@angular/core/testing';
import { ActivatedRoute, convertToParamMap, provideRouter } from '@angular/router';
import { vi } from 'vitest';
import { AuthService } from '../../../core/auth/auth.service';
import { LoginPage } from './login.page';

describe('LoginPage (redirección en 1 clic sin bucles)', () => {
  function setup(query: Record<string, string> = {}, loginImpl = vi.fn().mockResolvedValue(undefined)) {
    const authSpy = {
      loginWithKroniam: loginImpl,
      registerWithKroniam: vi.fn().mockResolvedValue(undefined),
      supportsRegistration: vi.fn().mockResolvedValue(true),
    };

    TestBed.resetTestingModule();
    TestBed.configureTestingModule({
      imports: [LoginPage],
      providers: [
        provideRouter([]),
        { provide: AuthService, useValue: authSpy },
        {
          provide: ActivatedRoute,
          useValue: { snapshot: { queryParamMap: convertToParamMap(query) } },
        },
      ],
    });

    return { fixture: TestBed.createComponent(LoginPage), authSpy };
  }

  it('inicia el acceso automáticamente al entrar a /login sin doble clic', async () => {
    const { fixture, authSpy } = setup();
    fixture.detectChanges();
    await fixture.whenStable();

    expect(authSpy.loginWithKroniam).toHaveBeenCalledWith('/dashboard');
  });

  it('no redirige automáticamente con ?reason=expired y muestra aviso al usuario', async () => {
    const { fixture, authSpy } = setup({ reason: 'expired' });
    fixture.detectChanges();
    await fixture.whenStable();
    fixture.detectChanges();

    expect(authSpy.loginWithKroniam).not.toHaveBeenCalled();
    expect(fixture.nativeElement.textContent).toContain('Tu sesión expiró o fue cerrada');
    expect(fixture.nativeElement.textContent).not.toContain('KronIAM');
  });

  it('no redirige automáticamente con ?manual=1 y muestra botón de respaldo', async () => {
    const { fixture, authSpy } = setup({ manual: '1' });
    fixture.detectChanges();
    await fixture.whenStable();
    fixture.detectChanges();

    expect(authSpy.loginWithKroniam).not.toHaveBeenCalled();
    expect(fixture.nativeElement.textContent).toContain('Iniciar sesión');
    expect(fixture.nativeElement.textContent).not.toContain('KronIAM');
  });

  it('muestra error amigable y recupera botones si falla el acceso automático', async () => {
    const { fixture } = setup({}, vi.fn().mockRejectedValue(new Error('Sin conexión')));
    fixture.detectChanges();
    await fixture.whenStable();
    fixture.detectChanges();

    expect(fixture.componentInstance.loading()).toBe(false);
    expect(fixture.nativeElement.textContent).toContain('Sin conexión');
  });
});
