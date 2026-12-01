import { CanActivateFn, Router } from '@angular/router';
import { inject } from '@angular/core';
import { UserStore } from '../state/user.store';
import { tokenStore } from './token.store';
import { StorageUtil } from '../../utils/storage';

export const AdminGuard: CanActivateFn = () => {
  const router = inject(Router);
  const userStore = inject(UserStore);

  const isAdmin =
    userStore.groups().includes('admin') ||
    userStore.groups().includes('curriculum:admin');

  if (!isAdmin) {
    router.navigateByUrl('/forbidden');
    return false;
  }

  return true;
};
