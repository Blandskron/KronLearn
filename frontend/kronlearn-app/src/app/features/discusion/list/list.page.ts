import {
  Component,
  OnInit,
  inject,
  signal,
} from '@angular/core';
import { CommonModule } from '@angular/common';
import { DiscusionApi } from '../discusion.api';
import { LeadershipQuestion, LeadershipAnswer } from '../models';
import { FormsModule } from '@angular/forms';

@Component({
  standalone: true,
  selector: 'discusion-list-page',
  templateUrl: './list.page.html',
  styleUrls: ['./list.page.css'],
  imports: [CommonModule, FormsModule],
})
export class ListPage implements OnInit {
  private api = inject(DiscusionApi);

  pregunta = signal<LeadershipQuestion | null>(null);
  respuestas = signal<LeadershipAnswer[]>([]);
  nuevaRespuesta = signal<string>('');
  animando = signal<boolean>(false);
  cargando = signal<boolean>(true);

  async ngOnInit() {
    await this.cargarPregunta();
  }

  async cargarPregunta() {
    try {
      this.cargando.set(true);
      const data = await this.api.getCurrentQuestion();
      this.pregunta.set(data);
      this.respuestas.set(data.answers);
    } catch (err) {
      console.error('❌ Error al obtener la pregunta:', err);
    } finally {
      this.cargando.set(false);
    }
  }

  async enviarRespuesta() {
    const texto = this.nuevaRespuesta().trim();
    if (!texto) return;

    try {
      await this.api.postAnswer(texto);
      this.nuevaRespuesta.set('');

      // 🔄 Animación de refresco
      this.animando.set(true);
      await this.cargarPregunta();
      setTimeout(() => this.animando.set(false), 1500);
    } catch (err) {
      console.error('❌ Error al enviar respuesta:', err);
    }
  }

  // ✅ Aquí está el método que faltaba
  trackById(index: number, item: LeadershipAnswer): number {
    return item.id;
  }
}
