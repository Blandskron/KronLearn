import { Routes } from '@angular/router';
import { AdminGuard } from '../../core/auth/admin.guard';

export const CERTIFICATES_ROUTES: Routes = [
  { path: '', redirectTo: 'verify', pathMatch: 'full' },
  { path: 'verify', loadComponent: () => import('./verify/verify.page').then(m => m.VerifyCertificatePage) },
  { path: 'download', loadComponent: () => import('./download/download.page').then(m => m.CertificateDownloadPage) },
  { path: 'preview', loadComponent: () => import('./preview/preview.page').then(m => m.CertificatePreviewPage) },
  { path: 'html', loadComponent: () => import('./html/html.page').then(m => m.CertificateHtmlPage) },
  { path: 'issue', canActivate: [AdminGuard], loadComponent: () => import('./issue/issue.page').then(m => m.IssueCertificatePage) },
];
