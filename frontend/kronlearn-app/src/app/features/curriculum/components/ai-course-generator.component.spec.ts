import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { Router, provideRouter } from '@angular/router';
import { of } from 'rxjs';
import { describe, expect, it, vi } from 'vitest';
import { ENV_SERVICES } from '../../../core/config/environment.token';
import { ToastService } from '../../../shared/services/toast.service';
import { CurriculumApi } from '../curriculum.api';
import { AiCourseGeneratorComponent } from './ai-course-generator.component';

describe('AiCourseGeneratorComponent · materialización por id (learning-paths, Ciclo 2)', () => {
  it('pide a learning-paths activar el curso solo con su course_id, nunca con el blueprint completo', async () => {
    const blueprint = { course_id: 'bp-1', topic: 'SQL', title: 'Ruta SQL', modules: [] };
    TestBed.configureTestingModule({
      imports: [AiCourseGeneratorComponent],
      providers: [
        provideHttpClient(),
        provideHttpClientTesting(),
        provideRouter([]),
        { provide: ENV_SERVICES, useValue: { levels: 'http://levels.test' } },
        { provide: CurriculumApi, useValue: { generateRoute: vi.fn().mockReturnValue(of(blueprint)) } },
        { provide: ToastService, useValue: { success: vi.fn(), error: vi.fn(), show: vi.fn() } },
      ],
    });
    vi.spyOn(TestBed.inject(Router), 'navigate').mockResolvedValue(true);
    const component = TestBed.createComponent(AiCourseGeneratorComponent).componentInstance;
    component.topic = 'SQL';

    const done = component.launchCourse();
    const http = TestBed.inject(HttpTestingController);
    const req = await vi.waitFor(() => http.expectOne('http://levels.test/api/v1/levels/courses/materialize'));
    expect(req.request.body).toEqual({ course_id: 'bp-1' });
    req.flush({});
    await done;
  });
});
