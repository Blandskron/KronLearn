import { Component, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { ReactiveFormsModule, FormBuilder, Validators } from '@angular/forms';
import { Router, RouterModule } from '@angular/router';
import { ProfileApi } from '../profile.api';
import { InitResponse, Profile } from '../models';
import { tokenStore } from '../../../core/auth/token.store';
import { ArrowLeft, LucideAngularModule, SunMoon } from 'lucide-angular';
import { ThemeService } from '../../../design-system';

@Component({
  standalone: true,
  selector: 'app-profile-init',
  imports: [CommonModule, ReactiveFormsModule, RouterModule, LucideAngularModule],
  templateUrl: './init.page.html',
  styleUrls: ['./init.page.css'],
  providers: [ProfileApi],
})
export class InitPage {
  private fb = inject(FormBuilder);
  private api = inject(ProfileApi);
  private router = inject(Router);
  private tokens = tokenStore();
  readonly theme = inject(ThemeService);
  readonly icons = { ArrowLeft, SunMoon };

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

  readonly languages = [
    { code: 'es', label: 'Español' },
    { code: 'en', label: 'English' },
    { code: 'pt', label: 'Português' },
    { code: 'fr', label: 'Français' },
    { code: 'de', label: 'Deutsch' },
    { code: 'it', label: 'Italiano' },
  ];

  form = this.fb.group({
    target_topic: ['', [Validators.required, Validators.minLength(2)]],
    prior_knowledge_level: ['beginner', [Validators.required]],
    pace: ['moderate', [Validators.required]],
    language: ['es', [Validators.required]],
    age: [25, [Validators.required, Validators.min(5), Validators.max(120)]],
    country: ['Chile', [Validators.required]],
  });

  ngOnInit() {
    this.detectCountry();
    this.verifyProfile();
  }

  /** 🌎 Inicializa el país sin exponer IP a servicios externos */
  private detectCountry() {
    const region = typeof navigator !== 'undefined' ? navigator.language?.split('-')[1] : '';
    const fallback = region ? region.toUpperCase() : 'Global';
    this.detectedCountryName.set(fallback);
    this.form.patchValue({ country: fallback });
    this.detectingCountry.set(false);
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
        const p = profile as { id?: number | string; profile_id?: string; segment?: string; target_topic?: string } | null;
        if (p && (p.profile_id || p.id) && (p.target_topic || p.segment)) {
          localStorage.setItem('profile', JSON.stringify(profile));
          localStorage.setItem('perfil_segmento', p.segment || 'alfa');
          this.router.navigateByUrl('/dashboard');
        } else {
          this.checkingProfile.set(false);
        }
      },
      error: (err: any) => {
        if (err.status === 404 || err.error?.detail === 'Perfil no encontrado') {
          console.warn('🧠 No hay perfil → iniciar flujo de creación.');
          this.checkingProfile.set(false);
        } else {
          console.error('❌ Error al verificar perfil:', err);
          this.checkingProfile.set(false);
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
    const { target_topic, prior_knowledge_level, pace, language, age, country } = this.form.value;

    this.api.init(
      user_ref,
      age!,
      country!,
      target_topic!,
      prior_knowledge_level || 'beginner',
      pace || 'moderate',
      language || 'es'
    ).subscribe({
      next: (res: any) => {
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
        this.loading.set(false);
      },
    });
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
