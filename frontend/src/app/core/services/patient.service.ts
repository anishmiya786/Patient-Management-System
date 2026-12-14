import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';
import { environment } from '../../../environments/environment';
import {
  Patient,
  PatientInput,
  UpsertBatchResult,
} from '../models/patient.model';

/**
 * Typed HTTP client for all Patient Management API calls (REQ-FE-018, REQ-INT-005).
 * Reads base URL strictly from environment configuration.
 */
@Injectable({ providedIn: 'root' })
export class PatientService {
  private readonly http = inject(HttpClient);
  private readonly patientsUrl = `${environment.apiBaseUrl.replace(/\/+$/, '')}/patients`;

  getPatients(): Observable<Patient[]> {
    return this.http.get<Patient[]>(this.patientsUrl);
  }

  getPatient(id: number): Observable<Patient> {
    return this.http.get<Patient>(`${this.patientsUrl}/${id}`);
  }

  createPatient(payload: PatientInput): Observable<Patient> {
    return this.http.post<Patient>(this.patientsUrl, payload);
  }

  updatePatient(id: number, payload: PatientInput): Observable<Patient> {
    return this.http.put<Patient>(`${this.patientsUrl}/${id}`, payload);
  }

  deletePatient(id: number): Observable<void> {
    return this.http.delete<void>(`${this.patientsUrl}/${id}`);
  }

  upsertBatch(
    items: (Partial<PatientInput> & { id?: number })[],
  ): Observable<UpsertBatchResult> {
    return this.http.post<UpsertBatchResult>(`${this.patientsUrl}/upsert-batch`, items);
  }
}
