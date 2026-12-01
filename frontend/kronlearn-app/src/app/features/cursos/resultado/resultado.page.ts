import { Component, OnInit, inject, signal } from '@angular/core';
import { ActivatedRoute, Router } from '@angular/router';
import { CommonModule } from '@angular/common';

@Component({
  standalone: true,
  selector: 'resultado-page',
  templateUrl: './resultado.page.html',
  styleUrls: ['./resultado.page.css'],
  imports: [CommonModule],
})
export class ResultadoPage implements OnInit {
  private route = inject(ActivatedRoute);
  private router = inject(Router);

  feedback = signal<string>('');
  superado = signal<boolean>(false);

  ngOnInit() {
    const params = this.route.snapshot.queryParams;
    this.feedback.set(params['feedback'] || '');
    this.superado.set(params['superado'] === 'true');
  }

  volver() {
    this.router.navigate(['/cursos/list']);
  }
}
