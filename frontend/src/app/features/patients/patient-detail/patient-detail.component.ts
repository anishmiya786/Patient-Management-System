import { DatePipe } from '@angular/common';
import {
  ChangeDetectionStrategy,
  Component,
  DestroyRef,
  OnInit,
  computed,
  inject,
  signal,
} from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { ActivatedRoute, Params, Router, RouterLink } from '@angular/router';
import { NgbModal } from '@ng-bootstrap/ng-bootstrap';
import { Patient } from '../../../core/models/patient.model';
import { ToastService } from '../../../core/services/toast.service';
import { PatientStateService } from '../../../core/state/patient-state.service';
import { parseApiError } from '../../../core/utils/api-error.util';
import { ConfirmDeleteModalComponent } from '../../../shared/components/confirm-delete-modal/confirm-delete-modal.component';
import { StatusBadgeComponent } from '../../../shared/components/status-badge/status-badge.component';

@Component({
  selector: 'app-patient-detail',
  standalone: true,
  imports: [DatePipe, RouterLink, StatusBadgeComponent],
  templateUrl: './patient-detail.component.html',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PatientDetailComponent implements OnInit {
  private readonly patientState = inject(PatientStateService);
  private readonly toastService = inject(ToastService);
  private readonly modalService = inject(NgbModal);
  private readonly route = inject(ActivatedRoute);
  private readonly router = inject(Router);
  private readonly destroyRef = inject(DestroyRef);

  protected readonly patientId = signal<number | null>(null);
  protected readonly patient = signal<Patient | null>(null);
  protected readonly loading = signal<boolean>(true);
  protected readonly notFound = signal<boolean>(false);
  protected readonly notFoundMessage = signal<string>(
    'We could not find a patient matching that ID.',
  );
  protected readonly errorMessage = signal<string | null>(null);
  protected readonly deleting = signal<boolean>(false);

  protected readonly backQueryParams = computed<Params>(() => {
    const lastQuery = this.patientState.lastListQuery();
    const params: Params = {};
    if (lastQuery.search.trim().length > 0) {
      params['search'] = lastQuery.search.trim();
    }
    if (lastQuery.page > 1) {
      params['page'] = lastQuery.page;
    }
    return params;
  });

  ngOnInit(): void {
    this.route.paramMap
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe((params) => {
        const rawId = Number(params.get('id'));
        if (!Number.isInteger(rawId) || rawId <= 0) {
          this.patientId.set(null);
          this.patient.set(null);
          this.loading.set(false);
          this.errorMessage.set(null);
          this.notFound.set(true);
          this.notFoundMessage.set('Invalid patient ID.');
          return;
        }

        this.patientId.set(rawId);
        this.loadPatient(rawId);
      });
  }

  protected onRetry(): void {
    const id = this.patientId();
    if (id !== null) {
      this.loadPatient(id);
    }
  }

  protected async confirmDelete(current: Patient): Promise<void> {
    if (this.deleting()) {
      return;
    }

    const modalRef = this.modalService.open(ConfirmDeleteModalComponent, {
      centered: true,
    });
    const instance = modalRef.componentInstance as ConfirmDeleteModalComponent;
    instance.patientId = current.id;
    instance.patientName = current.name;

    try {
      const confirmed = (await modalRef.result) as boolean;
      if (!confirmed) {
        return;
      }
    } catch {
      return;
    }

    this.deleting.set(true);
    this.patientState
      .deletePatient(current.id)
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: () => {
          this.deleting.set(false);
          this.toastService.show(`Deleted patient "${current.name || '#' + current.id}".`, 'info');
          void this.router.navigate(['/patients'], {
            queryParams: this.backQueryParams(),
          });
        },
        error: (err: unknown) => {
          this.deleting.set(false);
          const parsed = parseApiError(err, 'Failed to delete patient.');
          this.toastService.show(parsed.message, 'danger');
        },
      });
  }

  private loadPatient(id: number): void {
    this.loading.set(true);
    this.notFound.set(false);
    this.errorMessage.set(null);
    this.patient.set(null);

    this.patientState
      .getPatient(id)
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: (fetched) => {
          this.patient.set(fetched);
          this.loading.set(false);
        },
        error: (err: unknown) => {
          const parsed = parseApiError(err, 'Failed to load patient details.');
          this.loading.set(false);
          if (parsed.status === 404) {
            this.notFound.set(true);
            this.notFoundMessage.set(parsed.message);
          } else {
            this.errorMessage.set(parsed.message);
          }
        },
      });
  }
}
