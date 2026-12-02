import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { describe, expect, it, vi } from 'vitest';
import { ActividadApi } from '../actividad.api';
import { ActividadListPage } from './list.page';

describe('ActividadListPage', () => {
  it('muestra temas universales sin copy legacy de liderazgo', async () => {
    const apiMock = {
      getAll: vi.fn().mockResolvedValue([
        {
          id: 'tr-1',
          topic: 'Inteligencia Artificial',
          title: 'Aprendizaje Supervisado',
          question: '¿Qué es?',
          option_a: 'A',
          option_b: 'B',
          option_c: 'C',
          option_d: 'D',
        },
      ]),
    };

    await TestBed.configureTestingModule({
      imports: [ActividadListPage],
      providers: [provideRouter([]), { provide: ActividadApi, useValue: apiMock }],
    }).compileComponents();

    const fixture = TestBed.createComponent(ActividadListPage);
    fixture.detectChanges();
    await fixture.whenStable();
    fixture.detectChanges();

    const text = (fixture.nativeElement as HTMLElement).textContent || '';
    expect(text).toContain('Entrenamiento Rápido Interactivo');
    expect(text).toContain('Inteligencia Artificial');
    expect(text.toLowerCase()).not.toContain('liderazgo');
  });
});
