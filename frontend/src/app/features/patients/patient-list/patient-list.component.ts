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
import { NgbModal, NgbPagination } from '@ng-bootstrap/ng-bootstrap';
import { Patient, PatientViewMode } from '../../../core/models/patient.model';
import { ToastService } from '../../../core/services/toast.service';
import { PatientStateService } from '../../../core/state/patient-state.service';
import { parseApiError } from '../../../core/utils/api-error.util';
import { ConfirmDeleteModalComponent } from '../../../shared/components/confirm-delete-modal/confirm-delete-modal.component';
import { StatusBadgeComponent } from '../../../shared/components/status-badge/status-badge.component';

@Component({
  selector: 'app-patient-list',
  standalone: true,
  imports: [DatePipe, RouterLink, NgbPagination, StatusBadgeComponent],
  templateUrl: './patient-list.component.html',
  styleUrl: './patient-list.component.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PatientListComponent implements OnInit {
  private readonly patientState = inject(PatientStateService);
  private readonly toastService = inject(ToastService);
  private readonly modalService = inject(NgbModal);
  private readonly route = inject(ActivatedRoute);
  private readonly router = inject(Router);
  private readonly destroyRef = inject(DestroyRef);

  protected readonly pageSize = 5;
  protected readonly searchTerm = signal<string>('');
  protected readonly currentPage = signal<number>(1);

  protected readonly loading = this.patientState.loading;
  protected readonly error = this.patientState.error;
  protected readonly viewMode = this.patientState.viewMode;
  protected readonly allPatients = this.patientState.patients;

  protected readonly filteredPatients = computed<Patient[]>(() => {
    const query = this.searchTerm().trim().toLowerCase();
    const list = this.allPatients();
    if (!query) {
      return list;
    }

    return list.filter((patient) => {
      const nameMatches = patient.name.toLowerCase().includes(query);
      const notesMatches = (patient.notes ?? '').toLowerCase().includes(query);
      return nameMatches || notesMatches;
    });
  });

  protected readonly totalFiltered = computed<number>(() => this.filteredPatients().length);

  protected readonly totalPages = computed<number>(() =>
    Math.max(1, Math.ceil(this.totalFiltered() / this.pageSize)),
  );

  protected readonly safeCurrentPage = computed<number>(() =>
    Math.min(Math.max(1, this.currentPage()), this.totalPages()),
  );

  protected readonly paginatedPatients = computed<Patient[]>(() => {
    const startIndex = (this.safeCurrentPage() - 1) * this.pageSize;
    return this.filteredPatients().slice(startIndex, startIndex + this.pageSize);
  });

  protected readonly rangeStart = computed<number>(() =>
    this.totalFiltered() === 0 ? 0 : (this.safeCurrentPage() - 1) * this.pageSize + 1,
  );

  protected readonly rangeEnd = computed<number>(() =>
    Math.min(this.safeCurrentPage() * this.pageSize, this.totalFiltered()),
  );

  ngOnInit(): void {
    this.patientState.loadPatients();

    this.route.queryParamMap
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe((params) => {
        const search = params.get('search') ?? '';
        const rawPage = Number(params.get('page'));
        const page = Number.isInteger(rawPage) && rawPage >= 1 ? rawPage : 1;

        this.searchTerm.set(search);
        this.currentPage.set(page);
        this.patientState.setLastListQuery({ search, page });
      });
  }

  protected onSearchInput(event: Event): void {
    const target = event.target as HTMLInputElement | null;
    this.onSearchChange(target?.value ?? '');
  }

  protected onSearchChange(value: string): void {
    this.searchTerm.set(value);
    this.currentPage.set(1);
    this.syncQueryParams(value, 1);
  }

  protected clearSearch(): void {
    this.onSearchChange('');
  }

  protected onPageChange(page: number): void {
    const normalized = page >= 1 ? page : 1;
    this.currentPage.set(normalized);
    this.syncQueryParams(this.searchTerm(), normalized);
  }

  protected setViewMode(mode: PatientViewMode): void {
    this.patientState.setViewMode(mode);
  }

  protected onRetry(): void {
    this.patientState.loadPatients();
  }

  protected openPatientDetail(patientId: number): void {
    this.patientState.setLastListQuery({
      search: this.searchTerm(),
      page: this.safeCurrentPage(),
    });
    void this.router.navigate(['/patients', patientId]);
  }

  protected async confirmDelete(patient: Patient, event: Event): Promise<void> {
    event.stopPropagation();

    const modalRef = this.modalService.open(ConfirmDeleteModalComponent, {
      centered: true,
    });
    const instance = modalRef.componentInstance as ConfirmDeleteModalComponent;
    instance.patientId = patient.id;
    instance.patientName = patient.name;

    try {
      const confirmed = (await modalRef.result) as boolean;
      if (!confirmed) {
        return;
      }
    } catch {
      return;
    }

    this.patientState
      .deletePatient(patient.id)
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: () => {
          this.toastService.show(`Deleted patient "${patient.name || '#' + patient.id}".`, 'info');
          const adjustedPage = Math.min(this.currentPage(), this.totalPages());
          if (adjustedPage !== this.currentPage()) {
            this.onPageChange(adjustedPage);
          }
        },
        error: (err: unknown) => {
          const parsed = parseApiError(err, 'Failed to delete patient.');
          this.toastService.show(parsed.message, 'danger');
        },
      });
  }

  private syncQueryParams(search: string, page: number): void {
    const trimmed = search.trim();
    const queryParams: Params = {
      search: trimmed.length > 0 ? trimmed : null,
      page: page > 1 ? page : null,
    };

    this.patientState.setLastListQuery({ search: trimmed, page });

    void this.router.navigate([], {
      relativeTo: this.route,
      queryParams,
      replaceUrl: true,
    });
  }
}
