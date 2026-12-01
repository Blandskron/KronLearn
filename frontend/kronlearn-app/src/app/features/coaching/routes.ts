import { Routes } from '@angular/router';
import { ChatsPage } from './chats/chats.page';

export const COACHING_ROUTES: Routes = [
  {
    path: '',
    redirectTo: 'chats',
    pathMatch: 'full',
  },
  {
    path: 'chats',
    component: ChatsPage,
  },
];
