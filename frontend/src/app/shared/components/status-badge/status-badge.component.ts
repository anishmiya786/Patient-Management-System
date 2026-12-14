import { ChangeDetectionStrategy, Component, computed, input } from '@angular/core';
import { PatientStatus } from '../../../core/models/patient.model';

@Component({
  selector: 'app-status-badge',
  standalone: true,
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <span [class]="badgeClass()" [attr.aria-label]="'Status: ' + status()">
      <i [class]="iconClass()" aria-hidden="true"></i>
      {{ status() }}
    </span>
  `,
})
export class StatusBadgeComponent {
  readonly status = input.required<PatientStatus>();

  protected readonly badgeClass = computed<string>(() => {
    switch (this.status()) {
      case 'Checked':
        return 'badge rounded-pill text-bg-success d-inline-flex align-items-center gap-1 px-2 py-1';
      case 'Failed':
        return 'badge rounded-pill text-bg-danger d-inline-flex align-items-center gap-1 px-2 py-1';
      case 'Pending':
      default:
        return 'badge rounded-pill text-bg-warning text-dark d-inline-flex align-items-center gap-1 px-2 py-1';
    }
  });

  protected readonly iconClass = computed<string>(() => {
    switch (this.status()) {
      case 'Checked':
        return 'bi bi-check-circle-fill';
      case 'Failed':
        return 'bi bi-exclamation-octagon-fill';
      case 'Pending':
      default:
        return 'bi bi-clock-fill';
    }
  });
}
