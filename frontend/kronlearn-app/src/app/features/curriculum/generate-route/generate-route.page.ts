import { Component, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { CurriculumApi } from '../curriculum.api';

@Component({
  standalone: true,
  selector: 'app-curriculum-generate-route',
  imports: [CommonModule, FormsModule],
  templateUrl: './generate-route.page.html',
  styleUrls: ['./generate-route.page.css'],
  providers: [CurriculumApi],
})
export class GenerateRoutePage {
  private api = inject(CurriculumApi);

  payload = '{"user_ref":"me"}';
  resp = signal<any>(null);

  go() {
    this.api.generateRoute(JSON.parse(this.payload)).subscribe((r) => this.resp.set(r));
  }
}
