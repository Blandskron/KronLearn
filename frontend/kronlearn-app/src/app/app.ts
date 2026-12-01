import { Component } from '@angular/core'; 
import { RouterOutlet } from '@angular/router';
import { CommonModule } from '@angular/common';
import { ToastGlobalComponent } from './shared/components/toast-global/toast-global.component';

@Component({
  selector: 'app-root',
  standalone: true,
  imports: [RouterOutlet, CommonModule, ToastGlobalComponent],
  templateUrl: './app.html',
  styleUrls: ['./app.css']
})
export class App {}
