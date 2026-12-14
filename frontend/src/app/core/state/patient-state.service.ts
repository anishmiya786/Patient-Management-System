import { Injectable, computed, signal } from '@angular/core';
import { DEMO_PATIENTS } from '../data/demo-patients';
import {
  Patient,
  PatientInput,
  PatientListQuery,
  PatientStatusCounts,
  PatientViewMode,
} from '../models/patient.model';

const VIEW_MODE_STORAGE_KEY = 'pms_patient_view_mode';

function readStoredViewMode(): PatientViewMode {
  try {
    const saved = globalThis.localStorage?.getItem(VIEW_MODE_STORAGE_KEY);
    return saved === 'card' ? 'card' : 'table';
  } catch {
    return 'table';
  }
}

function formatUtcIsoNow(): string {
  return new Date().toISOString().slice(0, 19);
}

/**
 * Shared Angular Signals state store for patients (REQ-FE-019 through REQ-FE-021).
 *
 * Currently backed by static demo data (DEMO_PATIENTS) for UI/UX preview.
 * No live HTTP calls are made yet; in the API integration module, these actions
 * will delegate directly to PatientService without changing any component contracts.
 */
@Injectable({ providedIn: 'root' })
export class PatientStateService {
  private readonly _patients = signal<Patient[]>(
    DEMO_PATIENTS.map((patient) => ({ ...patient })),
  );
  private readonly _loading = signal<boolean>(false);
  private readonly _error = signal<string | null>(null);
  private readonly _viewMode = signal<PatientViewMode>(readStoredViewMode());
  private readonly _lastListQuery = signal<PatientListQuery>({ search: '', page: 1 });

  readonly patients = this._patients.asReadonly();
  readonly loading = this._loading.asReadonly();
  readonly error = this._error.asReadonly();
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
    this._loading.set(false);
    this._error.set(null);
  }

  getPatientById(id: number): Patient | undefined {
    return this._patients().find((patient) => patient.id === id);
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

  /**
   * Demo-mode create: stores in memory without duplicating backend status rules.
   * Assigns default placeholder status 'Pending' until connected to the Flask API.
   */
  createPatient(input: PatientInput): Patient {
    const current = this._patients();
    const nextId = current.reduce((maxId, item) => Math.max(maxId, item.id), 0) + 1;
    const now = formatUtcIsoNow();

    const created: Patient = {
      id: nextId,
      name: input.name,
      age: input.age,
      notes: input.notes,
      check_datetime: input.check_datetime,
      blood_group: input.blood_group,
      status: 'Pending',
      created_at: now,
      updated_at: now,
    };

    this._patients.set([...current, created]);
    return created;
  }

  /**
   * Demo-mode full replace: updates the 5 input fields in memory without computing
   * backend status rules on the client (status remains server-owned).
   */
  updatePatient(id: number, input: PatientInput): Patient | undefined {
    const existing = this.getPatientById(id);
    if (!existing) {
      return undefined;
    }

    const updated: Patient = {
      ...existing,
      name: input.name,
      age: input.age,
      notes: input.notes,
      check_datetime: input.check_datetime,
      blood_group: input.blood_group,
      updated_at: formatUtcIsoNow(),
    };

    this._patients.update((list) =>
      list.map((patient) => (patient.id === id ? updated : patient)),
    );
    return updated;
  }

  deletePatient(id: number): boolean {
    const exists = this.getPatientById(id) !== undefined;
    if (!exists) {
      return false;
    }

    this._patients.update((list) => list.filter((patient) => patient.id !== id));
    return true;
  }

  resetDemoData(): void {
    this._patients.set(DEMO_PATIENTS.map((patient) => ({ ...patient })));
    this._error.set(null);
    this._loading.set(false);
  }
}
