import { Component, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { Router } from '@angular/router';
import { Feedback, Profile } from '../models';

@Component({
  standalone: true,
  selector: 'app-profile-finalize',
  imports: [CommonModule],
  templateUrl: './finalize.page.html',
  styleUrls: ['./finalize.page.css'],
})
export class FinalizePage {
  private router = inject(Router);
  feedback = signal<Feedback | null>(null);
  profile = signal<Profile>({ id: 0, user_ref: '', age: 0, country: '', segment: 'Beta' });

  ngOnInit() {
    const feedbackData = localStorage.getItem('feedback');
    if (feedbackData) {
      this.feedback.set(JSON.parse(feedbackData));
    }

    const profileData = localStorage.getItem('profile');
    if (profileData) {
      this.profile.set(JSON.parse(profileData));
    }
  }

  startJourney() {
    // Navega directamente al primer curso disponible
    this.router.navigate(['/cursos']);
  }

  goToDashboard() {
    this.router.navigateByUrl('/dashboard');
  }
}
