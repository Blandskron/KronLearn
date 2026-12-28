import { UserStore } from '../../../core/state/user.store';
import { ChangeDetectionStrategy, Component, OnDestroy, OnInit, computed, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { CoachingApi, ChatResponse } from '../coaching.api';
import { ActivatedRoute } from '@angular/router';
import { HttpClientModule } from '@angular/common/http';
import { KlIconComponent } from '../../../design-system';

type Role = 'user' | 'assistant' | 'system';

interface ChatMessage {
  id: string;
  role: Role;
  content: string;
  at: Date;
}

@Component({
  standalone: true,
  selector: 'coaching-chats-page',
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './chats.page.html',
  styleUrls: ['./chats.page.css'],
  imports: [CommonModule, FormsModule, HttpClientModule, KlIconComponent],
})
export class ChatsPage implements OnInit, OnDestroy {
  private readonly userStore = inject(UserStore);
  private api = inject(CoachingApi);
  private route = inject(ActivatedRoute);

  inputText = signal<string>('');
  isSending = signal<boolean>(false);
  isTyping = signal<boolean>(false);

  emotionalState = signal<string | null>(null);
  keyPoints = signal<string[]>([]);
  lastInteractionAt = signal<string | null>(null);

  messages = signal<ChatMessage[]>([]);

  userName = signal<string>('');

  chatTitle = computed(() =>
    this.emotionalState()
      ? `Acompañamiento • ${this.capitalize(this.emotionalState()!)}`
      : 'Acompañamiento'
  );

  private typingTimer: ReturnType<typeof setTimeout> | null = null;

  ngOnInit(): void {
    const nameParam = this.route.snapshot.queryParamMap.get('name');
    if (nameParam && nameParam.trim().length > 0) {
      this.userName.set(nameParam.trim());
    } else {
      // El nombre viene de la sesión; el perfil ya no se guarda en el navegador.
      this.userName.set(this.userStore.user()?.username || 'Usuario');
    }

    this.bootstrapInit();
  }

  ngOnDestroy(): void {
    if (this.typingTimer) clearTimeout(this.typingTimer);
  }

  private async bootstrapInit() {
    this.pushSystem(`Iniciando sesión de acompañamiento para ${this.userName()}…`);

    this.isTyping.set(true);
    try {
      const res = await this.api.init(this.userName());
      this.consumeAssistant(res);
    } catch {
      this.pushSystem('No pude iniciar la conversación. Revisa tu API o la conexión.');
    } finally {
      this.stopTypingSoon();
    }
  }

  async send() {
    const text = this.inputText().trim();
    if (!text || this.isSending()) return;

    this.pushMsg('user', text);
    this.inputText.set('');
    this.isSending.set(true);
    this.isTyping.set(true);

    try {
      const res = await this.api.continue(this.userName(), text);
      this.consumeAssistant(res);
    } catch {
      this.pushSystem('Hubo un problema al continuar la conversación. Verifica tu sesión e intenta de nuevo.');
    } finally {
      this.isSending.set(false);
      this.stopTypingSoon();
      this.scrollToBottom();
    }
  }

  onEnter(event: Event) {
    const e = event as KeyboardEvent;
    if (!e.shiftKey) {
      e.preventDefault();
      this.send();
    }
  }

  private consumeAssistant(res: ChatResponse) {
    this.pushMsg('assistant', res.reply);
    this.emotionalState.set(res.emotional_state || null);
    this.keyPoints.set(Array.isArray(res.key_points) ? res.key_points : []);
    this.lastInteractionAt.set(res.last_interaction_at || null);
    this.scrollToBottom();
  }

  private pushMsg(role: Role, content: string) {
    this.messages.update((arr) => [
      ...arr,
      { id: crypto.randomUUID(), role, content, at: new Date() },
    ]);
  }

  private pushSystem(content: string) {
    this.pushMsg('system', content);
  }

  private stopTypingSoon() {
    if (this.typingTimer) clearTimeout(this.typingTimer);
    this.typingTimer = setTimeout(() => this.isTyping.set(false), 500);
  }

  private capitalize(s: string): string {
    return s.length ? s[0].toUpperCase() + s.slice(1) : s;
  }

  scrollToBottom() {
    setTimeout(() => {
      const box = document.querySelector('.chat-scroll');
      if (box) box.scrollTop = box.scrollHeight;
    }, 0);
  }

  quickPrompt(p: string) {
    this.inputText.set(p);
  }
}
