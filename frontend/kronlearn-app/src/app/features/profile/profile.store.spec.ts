import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { ProfileStore } from './profile.store';
import { learnerProfile } from './profile.testing';


describe('ProfileStore', () => {
  let http: HttpTestingController;
  let store: ProfileStore;

  beforeEach(() => {
    localStorage.setItem('profile', '{"segment":"alfa","age":30}');
    localStorage.setItem('perfil_segmento', 'alfa');
    TestBed.configureTestingModule({ providers: [provideHttpClient(), provideHttpClientTesting()] });
    http = TestBed.inject(HttpTestingController);
    store = TestBed.inject(ProfileStore);
  });

  afterEach(() => http.verify());

  it('borra del navegador los datos de perfil que guardaban versiones anteriores', () => {
    expect(localStorage.getItem('profile')).toBeNull();
    expect(localStorage.getItem('perfil_segmento')).toBeNull();
  });

  it('un perfil diagnosticado no tiene pasos pendientes', async () => {
    const pending = store.pendingRoute();
    http.expectOne((r) => r.url.endsWith('/api/v1/profile/me')).flush(learnerProfile());
    expect(await pending).toBeNull();
    expect(store.isDiagnosed()).toBe(true);
  });

  it('sin perfil (404) lleva al formulario y con diagnóstico pendiente lo retoma', async () => {
    let pending = store.pendingRoute();
    http.expectOne((r) => r.url.endsWith('/profile/me')).flush({}, { status: 404, statusText: 'Not Found' });
    expect(await pending).toBe('/profile/init');
    expect(store.state()).toBe('missing');

    pending = store.load(true).then(() => store.pendingRoute());
    http.expectOne((r) => r.url.endsWith('/profile/me')).flush(learnerProfile({ status: 'draft' }));
    expect(await pending).toBe('/profile/detect');
  });

  it('un error del servicio no se confunde con un perfil inexistente', async () => {
    const pending = store.pendingRoute();
    http.expectOne((r) => r.url.endsWith('/profile/me')).flush({}, { status: 503, statusText: 'x' });
    expect(await pending).toBeNull();
    expect(store.state()).toBe('error');
  });
});
