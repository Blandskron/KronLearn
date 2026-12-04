import { ChangeDetectionStrategy, Component, OnInit, inject, signal } from '@angular/core';
import { DatePipe } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { DiscusionApi } from '../discusion.api';
import { DebateAnswer, DebateQuestion } from '../models';

@Component({
  standalone: true,
  selector: 'discusion-list-page',
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './list.page.html',
  styleUrls: ['./list.page.css'],
  imports: [DatePipe, FormsModule],
})
export class ListPage implements OnInit {
  private readonly api = inject(DiscusionApi);

  readonly pregunta = signal<DebateQuestion | null>(null);
  readonly respuestas = signal<DebateAnswer[]>([]);
  readonly nuevaRespuesta = signal<string>('');
  readonly cargando = signal<boolean>(true);
  readonly enviando = signal<boolean>(false);
  readonly errorMsg = signal<string | null>(null);

  async ngOnInit(): Promise<void> {
    await this.cargarPregunta();
  }

  async cargarPregunta(): Promise<void> {
    try {
      this.cargando.set(true);
      this.errorMsg.set(null);
      const data = await this.api.getCurrentQuestion();
      this.pregunta.set(data);
      this.respuestas.set(data.answers ?? []);
    } catch {
      this.errorMsg.set('No se pudo cargar el debate comunitario. Intenta nuevamente.');
    } finally {
      this.cargando.set(false);
    }
  }

  async enviarRespuesta(): Promise<void> {
    const texto = this.nuevaRespuesta().trim();
    if (texto.length < 2 || this.enviando()) return;

    try {
      this.enviando.set(true);
      this.errorMsg.set(null);
      await this.api.postAnswer(texto, this.pregunta()?.topic);
      this.nuevaRespuesta.set('');
      await this.cargarPregunta();
    } catch {
      this.errorMsg.set('No se pudo publicar tu respuesta. Verifica que tenga al menos 2 caracteres.');
    } finally {
      this.enviando.set(false);
    }
  }
}
