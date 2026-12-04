import { ChangeDetectionStrategy, Component, OnInit, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { firstValueFrom } from 'rxjs';
import { AiDisclosureBadgeComponent, BentoCardComponent } from '../../../design-system';
import { CourseBlueprint, CurriculumApi, GenerateRouteRequest } from '../curriculum.api';

@Component({
  standalone: true,
  selector: 'app-curriculum-generate-route',
  imports: [FormsModule, BentoCardComponent, AiDisclosureBadgeComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './generate-route.page.html',
  styleUrls: ['./generate-route.page.css'],
})
export class GenerateRoutePage implements OnInit {
  private readonly api = inject(CurriculumApi);

  topic = '';
  learningGoalsText = 'Dominar fundamentos y práctica';
  priorKnowledgeLevel: GenerateRouteRequest['prior_knowledge_level'] = 'beginner';
  pace: GenerateRouteRequest['pace'] = 'moderate';
  language = 'es';
  readonly loading = signal(false);
  readonly loadingCourses = signal(false);
  readonly error = signal<string | null>(null);
  readonly resp = signal<CourseBlueprint | null>(null);
  readonly myCourses = signal<CourseBlueprint[]>([]);

  ngOnInit(): void {
    void this.loadMyCourses();
  }

  async loadMyCourses(): Promise<void> {
    this.loadingCourses.set(true);
    try {
      const courses = await firstValueFrom(this.api.getMyCourses(20, 0));
      this.myCourses.set(courses);
    } catch {
      this.myCourses.set([]);
    } finally {
      this.loadingCourses.set(false);
    }
  }

  async deleteSavedCourse(courseId: string): Promise<void> {
    try {
      await firstValueFrom(this.api.deleteCourse(courseId));
      this.myCourses.update((list) => list.filter((c) => c.course_id !== courseId));
    } catch {
      this.error.set('No se pudo eliminar la ruta seleccionada.');
    }
  }

  async go(): Promise<void> {
    const cleanTopic = this.topic.trim();
    if (cleanTopic.length < 2 || this.loading()) return;

    const goals = this.learningGoalsText
      .split('\n')
      .map((g) => g.trim())
      .filter(Boolean);

    const request: GenerateRouteRequest = {
      topic: cleanTopic,
      learning_goals: goals.length > 0 ? goals : [`Dominar fundamentos de ${cleanTopic}`],
      prior_knowledge_level: this.priorKnowledgeLevel,
      pace: this.pace,
      language: this.language.trim().slice(0, 10) || 'es',
    };

    this.loading.set(true);
    this.error.set(null);
    try {
      const result = await firstValueFrom(this.api.generateRoute(request));
      this.resp.set(result);
      await this.loadMyCourses();
    } catch {
      this.error.set('No se pudo generar la ruta. Verifica el tema y los parámetros ingresados.');
    } finally {
      this.loading.set(false);
    }
  }
}
