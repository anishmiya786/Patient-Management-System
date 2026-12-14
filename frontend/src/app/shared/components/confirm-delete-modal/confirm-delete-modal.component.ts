import { ChangeDetectionStrategy, Component, inject } from '@angular/core';
import { NgbActiveModal } from '@ng-bootstrap/ng-bootstrap';

@Component({
  selector: 'app-confirm-delete-modal',
  standalone: true,
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div class="modal-header">
      <h5 class="modal-title d-flex align-items-center gap-2">
        <i class="bi bi-exclamation-triangle-fill text-danger" aria-hidden="true"></i>
        Confirm Patient Deletion
      </h5>
      <button
        type="button"
        class="btn-close"
        aria-label="Close"
        (click)="activeModal.dismiss('cancel')"
      ></button>
    </div>
    <div class="modal-body">
      <p class="mb-2">
        Are you sure you want to delete patient <strong>{{ patientName }}</strong>
        <span class="text-muted">(ID #{{ patientId }})</span>?
      </p>
      <p class="text-muted small mb-0">This action cannot be undone.</p>
    </div>
    <div class="modal-footer">
      <button
        type="button"
        class="btn btn-outline-secondary"
        (click)="activeModal.dismiss('cancel')"
      >
        Cancel
      </button>
      <button
        type="button"
        class="btn btn-danger"
        data-testid="confirm-delete-btn"
        (click)="activeModal.close(true)"
      >
        <i class="bi bi-trash me-1" aria-hidden="true"></i>Delete Patient
      </button>
    </div>
  `,
})
export class ConfirmDeleteModalComponent {
  readonly activeModal = inject(NgbActiveModal);

  patientId = 0;
  patientName = '';
}
