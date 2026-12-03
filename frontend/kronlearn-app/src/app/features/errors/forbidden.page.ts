import { ChangeDetectionStrategy, Component } from '@angular/core';
import { RouterModule } from '@angular/router';

@Component({
  standalone: true,
  selector: 'app-forbidden-page',
  imports: [RouterModule],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <main class="kl-error-shell">
      <section class="kl-error-card" aria-labelledby="forbidden-title">
        <p class="kl-error-code">403</p>
        <h1 id="forbidden-title">Acceso denegado</h1>
        <p class="kl-error-desc">No tienes permisos suficientes para acceder a esta sección.</p>
        <div class="kl-error-actions">
          <a routerLink="/dashboard" class="btn btn-primary">Volver al Dashboard</a>
          <a routerLink="/" class="btn btn-secondary">Ir al inicio</a>
        </div>
      </section>
    </main>
  `,
  styles: [`
    .kl-error-shell {
      min-height: 100vh;
      display: grid;
      place-items: center;
      padding: var(--space-6);
      background: var(--bg-canvas);
      color: var(--text-primary);
    }
    .kl-error-card {
      max-width: 460px;
      width: 100%;
      text-align: center;
      padding: var(--space-8);
      border-radius: var(--radius-xl);
      background: var(--bg-glass);
      border: 1px solid var(--border-subtle);
      box-shadow: var(--shadow-soft);
    }
    .kl-error-code {
      margin: 0;
      font-family: var(--font-display);
      font-size: 3rem;
      font-weight: 800;
      color: var(--danger-rose);
    }
    .kl-error-desc {
      color: var(--text-secondary);
      margin: var(--space-3) 0 var(--space-6);
    }
    .kl-error-actions {
      display: flex;
      justify-content: center;
      flex-wrap: wrap;
      gap: var(--space-3);
    }
  `],
})
export class ForbiddenPage {}
