import { ChangeDetectionStrategy, Component, computed, input } from '@angular/core';

export type KlIconCategory = 'subjects' | 'achievements' | 'illustrations' | 'mascot';

@Component({
  selector: 'kl-icon',
  standalone: true,
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <img
      [src]="assetSrc()"
      [width]="size()"
      [height]="size()"
      [alt]="decorative() ? '' : label()"
      [attr.aria-hidden]="decorative() ? 'true' : null"
      loading="lazy"
      decoding="async"
      class="kl-icon"
    />
  `,
  styles: [`
    .kl-icon {
      display: inline-block;
      object-fit: contain;
      vertical-align: middle;
      user-select: none;
    }
  `],
})
export class KlIconComponent {
  readonly name = input.required<string>();
  readonly category = input<KlIconCategory>('subjects');
  readonly size = input<number>(48);
  readonly decorative = input<boolean>(true);
  readonly label = input<string>('');

  readonly assetSrc = computed(() => {
    const safeName = this.name().replace(/[^a-z0-9-]/gi, '');
    const cat = this.category();
    if (cat === 'mascot' || cat === 'illustrations') {
      return `/assets/${cat}/${safeName}.svg`;
    }
    return `/assets/icons/${cat}/${safeName}.svg`;
  });
}
