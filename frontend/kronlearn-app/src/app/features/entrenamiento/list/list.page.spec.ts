import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { describe, expect, it, vi } from 'vitest';
import { EntrenamientoApi } from '../entrenamiento.api';
import { ListPage } from './list.page';

describe('Entrenamiento ListPage (Glosario Universal)', () => {
  it('renderiza temas accesibles con botones, filtra por búsqueda y enlaza a SM-2', async () => {
    const apiMock = {
      getCompetencias: vi.fn().mockResolvedValue([
        {
          competencia: 'Inteligencia Artificial',
          palabras: [
            { id: 't1', competencia: 'Inteligencia Artificial', palabra: 'Embedding', significado: 'Vector semántico' },
          ],
        },
        {
          competencia: 'Finanzas Personales',
          palabras: [
            { id: 't2', competencia: 'Finanzas Personales', palabra: 'Liquidez', significado: 'Acceso rápido a efectivo' },
          ],
        },
      ]),
    };

    await TestBed.configureTestingModule({
      imports: [ListPage],
      providers: [provideRouter([]), { provide: EntrenamientoApi, useValue: apiMock }],
    }).compileComponents();

    const fixture = TestBed.createComponent(ListPage);
    fixture.detectChanges();
    await fixture.whenStable();
    fixture.detectChanges();

    const el = fixture.nativeElement as HTMLElement;
    const buttons = el.querySelectorAll('button.competencia-card');
    expect(buttons.length).toBe(2);
    expect(el.textContent).toContain('Repaso Espaciado (SM-2)');

    fixture.componentInstance.searchQuery.set('Embedding');
    fixture.detectChanges();
    expect(el.querySelectorAll('button.competencia-card').length).toBe(1);
  });
});
