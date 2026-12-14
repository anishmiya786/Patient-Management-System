import { ChangeDetectionStrategy, Component, inject } from '@angular/core';
import { NgbToast } from '@ng-bootstrap/ng-bootstrap';
import { ToastMessage, ToastService } from '../../../core/services/toast.service';

@Component({
  selector: 'app-toast-container',
  standalone: true,
  imports: [NgbToast],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div
      class="toast-container position-fixed top-0 end-0 p-3"
      style="z-index: 1200; margin-top: 3.5rem;"
      aria-live="polite"
      aria-atomic="true"
    >
      @for (toast of toasts(); track toast.id) {
        <ngb-toast
          [class]="toastClass(toast)"
          [autohide]="true"
          [delay]="toast.delayMs"
          (hidden)="dismiss(toast.id)"
        >
          <div class="d-flex align-items-center justify-content-between gap-2">
            <span>{{ toast.text }}</span>
            <button
              type="button"
              class="btn-close btn-close-sm"
              [class.btn-close-white]="toast.variant !== 'warning'"
              aria-label="Close notification"
              (click)="dismiss(toast.id)"
            ></button>
          </div>
        </ngb-toast>
      }
    </div>
  `,
})
export class ToastContainerComponent {
  private readonly toastService = inject(ToastService);

  protected readonly toasts = this.toastService.toasts;

  protected toastClass(toast: ToastMessage): string {
    switch (toast.variant) {
      case 'success':
        return 'text-bg-success border-0 shadow';
      case 'warning':
        return 'text-bg-warning text-dark border-0 shadow';
      case 'danger':
        return 'text-bg-danger border-0 shadow';
      case 'info':
      default:
        return 'text-bg-primary border-0 shadow';
    }
  }

  protected dismiss(id: number): void {
    this.toastService.dismiss(id);
  }
}
