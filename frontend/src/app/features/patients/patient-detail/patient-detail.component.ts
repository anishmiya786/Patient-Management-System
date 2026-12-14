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
  protected readonly loading = this.patientState.loading;

  protected readonly patient = computed<Patient | undefined>(() => {
    const id = this.patientId();
    if (id === null) {
      return undefined;
    }
    return this.patientState.getPatientById(id);
  });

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
        this.patientId.set(Number.isInteger(rawId) && rawId > 0 ? rawId : null);
      });
  }

  protected async confirmDelete(patient: Patient): Promise<void> {
    const modalRef = this.modalService.open(ConfirmDeleteModalComponent, {
      centered: true,
    });
    const instance = modalRef.componentInstance as ConfirmDeleteModalComponent;
    instance.patientId = patient.id;
    instance.patientName = patient.name;

    try {
      const confirmed = (await modalRef.result) as boolean;
      if (confirmed) {
        const deleted = this.patientState.deletePatient(patient.id);
        if (deleted) {
          this.toastService.show(`Deleted patient "${patient.name}" (demo mode).`, 'info');
          void this.router.navigate(['/patients'], {
            queryParams: this.backQueryParams(),
          });
        }
      }
    } catch {
      // Modal dismissed
    }
  }
}
