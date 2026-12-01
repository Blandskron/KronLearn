// src/app/features/errors/not-found.page.ts
import { Component, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { Router } from '@angular/router';

@Component({
  standalone: true,
  selector: 'app-not-found',
  templateUrl: './not-found.page.html',
  styleUrls: ['./not-found.page.css'],
  imports: [CommonModule],
})
export class NotFoundPage implements OnInit {
  countdown = 5;
  private intervalId?: any;

  // 👇 hacerlo público para acceso desde la vista
  constructor(public router: Router) {}

  ngOnInit() {
    this.intervalId = setInterval(() => {
      this.countdown--;
      if (this.countdown <= 0) {
        clearInterval(this.intervalId);
        this.router.navigateByUrl('/login');
      }
    }, 1000);
  }

  // 👇 método para redirección manual desde el botón
  goToLogin() {
    this.router.navigateByUrl('/login');
  }
}
