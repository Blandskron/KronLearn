import { Component, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { CurriculumApi } from '../curriculum.api';

@Component({
  standalone: true,
  selector: 'app-curriculum-approve-level',
  imports: [CommonModule, FormsModule],
  templateUrl: './approve-level.page.html',
  styleUrls: ['./approve-level.page.css'],
  providers: [CurriculumApi],
})
export class ApproveLevelPage {
  private api = inject(CurriculumApi);

  levelId = '';
  decision: 'approved' | 'changes_requested' | 'rejected' = 'approved';
  resp = signal<any>(null);

  go() {
    this.api.approveLevel(this.levelId, this.decision).subscribe((r) => this.resp.set(r));
  }
}
