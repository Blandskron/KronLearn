import { Component, OnInit, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { Router } from '@angular/router';
import { ActividadApi, Training } from '../actividad.api';
import {
  DragDropModule,
  CdkDragDrop,
  transferArrayItem,
  moveItemInArray,
} from '@angular/cdk/drag-drop';

interface Option {
  key: string;
  text: string;
}

@Component({
  standalone: true,
  selector: 'actividad-play-page',
  templateUrl: './play.page.html',
  styleUrls: ['./play.page.css'],
  imports: [CommonModule, DragDropModule],
})
export class ActividadPlayPage implements OnInit {
  private api = inject(ActividadApi);
  private router = inject(Router);

  activities = signal<Training[]>([]);
  currentIndex = signal<number>(0);
  loading = signal<boolean>(true);

  feedback = signal<string>('');
  // listas para CDK
  options: Option[] = [];
  answer: Option[] = []; // capacidad 1 (zona de respuesta)

  get current() {
    return this.activities()[this.currentIndex()];
  }

  async ngOnInit() {
    try {
      const data = await this.api.getAll();
      this.activities.set(data);
      if (data.length > 0) {
        this.resetForCurrent();
      } else {
        this.feedback.set('No hay actividades disponibles en este momento.');
      }
    } catch (err) {
      console.error('❌ Error al cargar preguntas', err);
    } finally {
      this.loading.set(false);
    }
  }

  // reconstruye opciones/answer al cambiar de pregunta
  private resetForCurrent() {
    const c = this.current;
    this.options = [
      { key: 'A', text: c.option_a },
      { key: 'B', text: c.option_b },
      { key: 'C', text: c.option_c },
      { key: 'D', text: c.option_d },
    ];
    this.answer = [];
    this.feedback.set('');
  }

  // manejo de drop entre listas CDK
  drop(event: CdkDragDrop<Option[]>) {
    // mismo contenedor: reordenar (no lo usamos mucho pero queda pulido)
    if (event.previousContainer === event.container) {
      moveItemInArray(
        event.container.data,
        event.previousIndex,
        event.currentIndex
      );
      return;
    }

    // distinto contenedor: mover
    // restringimos a capacidad 1 en la zona de respuesta
    if (event.container.id === 'answerList' && this.answer.length >= 1) return;

    transferArrayItem(
      event.previousContainer.data,
      event.container.data,
      event.previousIndex,
      event.currentIndex
    );

    // si se soltó en la respuesta, validamos
    if (event.container.id === 'answerList') {
      const picked = this.answer[0];
      if (!picked) return;
      this.evaluatePicked(picked);
    }
  }

  /** Selección accesible por clic o teclado */
  selectOption(option: Option) {
    if (!this.current) return;
    this.answer = [option];
    this.options = this.options.filter((o) => o.key !== option.key);
    this.evaluatePicked(option);
  }

  private async evaluatePicked(picked: Option) {
    let isCorrect = false;
    try {
      if (this.current.correct_option) {
        isCorrect = picked.key.toUpperCase() === this.current.correct_option.toUpperCase();
      } else {
        const res = await this.api.checkAnswer(this.current.id, picked.key);
        isCorrect = res.correct;
      }
    } catch (err) {
      console.error('❌ Error al validar respuesta', err);
      this.feedback.set('⚠️ No se pudo validar tu respuesta. Intenta nuevamente.');
      return;
    }

    if (isCorrect) {
      this.feedback.set('🎉 ¡Excelente! Respuesta correcta.');
      setTimeout(() => this.next(), 900);
    } else {
      this.feedback.set('❌ Inténtalo otra vez.');
      setTimeout(() => {
        if (this.answer.length > 0) {
          transferArrayItem(this.answer, this.options, 0, this.options.length);
        }
        this.feedback.set('');
      }, 800);
    }
  }

  next() {
    if (this.currentIndex() < this.activities().length - 1) {
      this.currentIndex.update((i) => i + 1);
      this.resetForCurrent();
    } else {
      this.feedback.set('✅ Has completado todas las actividades.');
      setTimeout(() => this.router.navigate(['/dashboard']), 1200);
    }
  }
}
