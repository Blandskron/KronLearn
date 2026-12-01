import { Component, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { ReactiveFormsModule, FormBuilder, Validators } from '@angular/forms';
import { Router } from '@angular/router';
import { ProfileApi } from '../profile.api';
import { InitResponse, Profile } from '../models';
import { tokenStore } from '../../../core/auth/token.store';

@Component({
  standalone: true,
  selector: 'app-profile-init',
  imports: [CommonModule, ReactiveFormsModule],
  templateUrl: './init.page.html',
  styleUrls: ['./init.page.css'],
  providers: [ProfileApi],
})
export class InitPage {
  private fb = inject(FormBuilder);
  private api = inject(ProfileApi);
  private router = inject(Router);
  private tokens = tokenStore();

  loading = signal(false);
  detectingCountry = signal(true);
  detectedCountryName = signal<string>('Chile');
  checkingProfile = signal(true); // 🧭 Loader inicial mientras se verifica el perfil

  readonly latamCountries: string[] = [
    'Argentina', 'Bolivia', 'Brasil', 'Chile', 'Colombia', 'Costa Rica', 'Cuba',
    'Ecuador', 'El Salvador', 'Guatemala', 'Honduras', 'México', 'Nicaragua',
    'Panamá', 'Paraguay', 'Perú', 'Puerto Rico', 'República Dominicana',
    'Uruguay', 'Venezuela',
  ];

  form = this.fb.group({
    target_topic: ['', [Validators.required, Validators.minLength(2)]],
    prior_knowledge_level: ['beginner', [Validators.required]],
    pace: ['moderate', [Validators.required]],
    age: [25, [Validators.required, Validators.min(5), Validators.max(120)]],
    country: ['Chile', [Validators.required]],
  });

  ngOnInit() {
    this.detectCountry();
    this.verifyProfile();
  }

  /** 🌎 Detecta el país automáticamente mediante ipapi.co (sin restringir a LATAM) */
  private detectCountry() {
    fetch('https://ipapi.co/json/')
      .then((res) => res.json())
      .then((data) => {
        const name = (data?.country_name as string) || 'Global';
        this.detectedCountryName.set(name);
        this.form.patchValue({ country: name });
      })
      .catch(() => this.form.patchValue({ country: 'Global' }))
      .finally(() => this.detectingCountry.set(false));
  }

  /** 🔍 Verifica si el usuario ya tiene un perfil creado */
  private verifyProfile() {
    const token = this.tokens.accessToken();
    if (!token) {
      console.warn('🚫 No hay token, redirigiendo a login.');
      this.router.navigateByUrl('/login');
      return;
    }

    // Si ya está en cache local, verificar que tenga el segmento guardado
    const cached = localStorage.getItem('profile');
    if (cached) {
      try {
        const profile = JSON.parse(cached);
        // Guardar segmento si no existe
        if (profile.segment && !localStorage.getItem('perfil_segmento')) {
          localStorage.setItem('perfil_segmento', profile.segment);
        }
      } catch (e) {
        console.warn('Error al parsear perfil en cache');
      }
      console.log('📦 Perfil en cache detectado → redirigiendo a Dashboard.');
      this.router.navigateByUrl('/dashboard');
      return;
    }

    this.api.getMyProfile().subscribe({
      next: (profile: Profile) => {
        if (profile && profile.id && profile.segment) {
          console.log('🟢 Perfil existente → Dashboard.');
          localStorage.setItem('profile', JSON.stringify(profile));
          localStorage.setItem('perfil_segmento', profile.segment);
          this.router.navigateByUrl('/dashboard');
        } else {
          console.warn('⚠️ Perfil incompleto → mostrar formulario Init.');
          this.checkingProfile.set(false);
        }
      },
      error: (err: any) => {
        if (err.status === 404 || err.error?.detail === 'Perfil no encontrado') {
          console.warn('🧠 No hay perfil → iniciar flujo de creación.');
          this.checkingProfile.set(false);
        } else {
          console.error('❌ Error al verificar perfil:', err);
          alert('Error al verificar tu perfil. Inicia sesión nuevamente.');
          this.router.navigateByUrl('/login');
        }
      },
    });
  }

  /** 🚀 Envía los datos del formulario para crear el perfil cognitivo */
  submit() {
    if (this.form.invalid) return;
    this.loading.set(true);

    const token = this.tokens.accessToken();
    const user_ref = this.getUserIdFromToken(token || '');
    const { target_topic, prior_knowledge_level, pace, age, country } = this.form.value;

    // Pequeño delay visual
    setTimeout(() => {
      this.api.init(
        user_ref,
        age!,
        country!,
        target_topic!,
        prior_knowledge_level || 'beginner',
        pace || 'moderate'
      ).subscribe({
        next: (res: any) => {
          console.log('🆕 Perfil universal creado correctamente.');
          const profileObj = res.learner_profile ?? res.profile;
          localStorage.setItem('profile', JSON.stringify(profileObj));
          if (profileObj?.segment) {
            localStorage.setItem('perfil_segmento', profileObj.segment);
          }
          localStorage.setItem('scenarios', JSON.stringify(res.scenarios));
          this.router.navigateByUrl('/profile/detect');
        },
        error: (err: any) => {
          console.error('❌ Error al crear perfil:', err);
          alert('Hubo un problema al crear tu perfil. Inténtalo nuevamente.');
          this.loading.set(false);
        },
      });
    }, 1000);
  }

  /** 🔐 Extrae el user_ref (ID) desde el JWT */
  private getUserIdFromToken(token: string): string {
    try {
      const payload = JSON.parse(atob(token.split('.')[1]));
      return payload.sub || payload.user_id || payload.userId || 'me';
    } catch {
      return 'me';
    }
  }
}
