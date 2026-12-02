import { Component, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { Router } from '@angular/router';
import { ProfileApi } from '../profile.api';
import { Scenario, AnswersPayload, AnswerItem } from '../models';

@Component({
  standalone: true,
  selector: 'app-profile-detect',
  imports: [CommonModule],
  templateUrl: './detect.page.html',
  styleUrls: ['./detect.page.css'],
  providers: [ProfileApi],
})
export class DetectPage {
  private api = inject(ProfileApi);
  private router = inject(Router);

  scenarios = signal<Scenario[]>([]);
  currentIndex = signal(0);
  answers = signal<AnswerItem[]>([]);
  profileId = signal<number>(0);
  isProcessing = signal(false);

  ngOnInit() {
    const profile = JSON.parse(localStorage.getItem('profile') || '{}');
    const scenarios = JSON.parse(localStorage.getItem('scenarios') || '[]');
    if (!Array.isArray(scenarios) || scenarios.length === 0) {
      void this.router.navigateByUrl('/profile/init');
      return;
    }
    this.profileId.set(profile.id);
    this.scenarios.set(scenarios);
  }

  choose(option: 'option_a' | 'option_b' | 'option_c') {
    if (this.isProcessing()) return; // bloquear clicks mientras procesa

    const current = this.scenarios()[this.currentIndex()];
    this.answers.update((arr) => [
      ...arr,
      { scenario_id: current.id, selected_option: option },
    ]);

    if (this.currentIndex() < this.scenarios().length - 1) {
      this.currentIndex.update((i) => i + 1);
    } else {
      this.finish();
    }
  }

  finish() {
    this.isProcessing.set(true);

    const payload: AnswersPayload = {
      profile_id: this.profileId(),
      answers: this.answers() as AnswerItem[],
    };

    this.api.submitAnswers(payload).subscribe({
      next: (res) => {
        localStorage.setItem('feedback', JSON.stringify(res.feedback));
        this.router.navigateByUrl('/profile/finalize');
      },
      error: (err) => {
        console.error(err);
        this.isProcessing.set(false);
      },
    });
  }
}
