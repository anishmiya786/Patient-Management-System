import { Injectable, computed, inject, signal } from '@angular/core';
import { Observable, tap } from 'rxjs';
import {
  Patient,
  PatientInput,
  PatientListQuery,
  PatientStatusCounts,
  PatientViewMode,
} from '../models/patient.model';
import { PatientService } from '../services/patient.service';
import { parseApiError } from '../utils/api-error.util';

const VIEW_MODE_STORAGE_KEY = 'pms_patient_view_mode';

function readStoredViewMode(): PatientViewMode {
  try {
    const saved = globalThis.localStorage?.getItem(VIEW_MODE_STORAGE_KEY);
    return saved === 'card' ? 'card' : 'table';
  } catch {
    return 'table';
  }
}

/**
 * Shared Angular Signals state store for patients (REQ-FE-019 through REQ-FE-021).
 *
 * All reads and writes go exclusively through PatientService (Flask REST API).
 * Status counts are derived reactively via computed() so the top navbar summary
 * updates immediately on create, edit, or delete without @Input/@Output or polling.
 */
@Injectable({ providedIn: 'root' })
export class PatientStateService {
  private readonly patientService = inject(PatientService);

  private readonly _patients = signal<Patient[]>([]);
  private readonly _loading = signal<boolean>(false);
  private readonly _error = signal<string | null>(null);
  private readonly _initialized = signal<boolean>(false);
  private readonly _viewMode = signal<PatientViewMode>(readStoredViewMode());
  private readonly _lastListQuery = signal<PatientListQuery>({ search: '', page: 1 });

  readonly patients = this._patients.asReadonly();
  readonly loading = this._loading.asReadonly();
  readonly error = this._error.asReadonly();
  readonly initialized = this._initialized.asReadonly();
  readonly viewMode = this._viewMode.asReadonly();
  readonly lastListQuery = this._lastListQuery.asReadonly();

  readonly statusCounts = computed<PatientStatusCounts>(() => {
    const list = this._patients();
    let pending = 0;
    let checked = 0;
    let failed = 0;

    for (const patient of list) {
      if (patient.status === 'Pending') {
        pending += 1;
      } else if (patient.status === 'Checked') {
        checked += 1;
      } else if (patient.status === 'Failed') {
        failed += 1;
      }
    }

    return { pending, checked, failed, total: list.length };
  });

  loadPatients(): void {
    this._loading.set(true);
    this._error.set(null);

    this.patientService.getPatients().subscribe({
      next: (patients) => {
        this._patients.set(patients);
        this._initialized.set(true);
        this._loading.set(false);
      },
      error: (err: unknown) => {
        const parsed = parseApiError(err, 'Failed to load patients.');
        this._error.set(parsed.message);
        this._loading.set(false);
      },
    });
  }

  ensureLoaded(): void {
    if (!this._initialized() && !this._loading()) {
      this.loadPatients();
    }
  }

  getPatient(id: number): Observable<Patient> {
    return this.patientService.getPatient(id).pipe(
      tap((fetched) => {
        if (this._initialized()) {
          this._patients.update((list) => {
            const exists = list.some((item) => item.id === fetched.id);
            if (!exists) {
              return [...list, fetched].sort((a, b) => a.id - b.id);
            }
            return list.map((item) => (item.id === fetched.id ? fetched : item));
          });
        }
      }),
    );
  }

  createPatient(input: PatientInput): Observable<Patient> {
    return this.patientService.createPatient(input).pipe(
      tap((created) => {
        this._patients.update((list) =>
          [...list.filter((item) => item.id !== created.id), created].sort(
            (a, b) => a.id - b.id,
          ),
        );
      }),
    );
  }

  updatePatient(id: number, input: PatientInput): Observable<Patient> {
    return this.patientService.updatePatient(id, input).pipe(
      tap((updated) => {
        this._patients.update((list) => {
          const exists = list.some((item) => item.id === updated.id);
          if (!exists) {
            return [...list, updated].sort((a, b) => a.id - b.id);
          }
          return list.map((item) => (item.id === updated.id ? updated : item));
        });
      }),
    );
  }

  deletePatient(id: number): Observable<void> {
    return this.patientService.deletePatient(id).pipe(
      tap(() => {
        this._patients.update((list) => list.filter((item) => item.id !== id));
        this.loadPatients();
      }),
    );
  }

  setViewMode(mode: PatientViewMode): void {
    this._viewMode.set(mode);
    try {
      globalThis.localStorage?.setItem(VIEW_MODE_STORAGE_KEY, mode);
    } catch {
      // Ignore storage errors in restricted browsing contexts
    }
  }

  setLastListQuery(query: PatientListQuery): void {
    this._lastListQuery.set({
      search: query.search,
      page: query.page >= 1 ? query.page : 1,
    });
  }
}
