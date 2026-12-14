import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { environment } from '../../../environments/environment';
import { Patient } from '../models/patient.model';
import { PatientStateService } from './patient-state.service';

function makePatient(id: number, status: Patient['status'], name = `Patient ${id}`): Patient {
  return {
    id,
    name,
    age: 35,
    notes: status === 'Checked' ? 'Urgent note' : null,
    check_datetime: '2026-11-10T09:30:00',
    blood_group: 'O+',
    status,
    created_at: '2026-11-10T09:31:12',
    updated_at: '2026-11-10T09:31:12',
  };
}

describe('PatientStateService', () => {
  let service: PatientStateService;
  let httpMock: HttpTestingController;
  const baseUrl = `${environment.apiBaseUrl.replace(/\/+$/, '')}/patients`;

  beforeEach(() => {
    localStorage.clear();
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    service = TestBed.inject(PatientStateService);
    httpMock = TestBed.inject(HttpTestingController);
  });

  afterEach(() => {
    httpMock.verify();
  });

  it('should start empty with no static data and compute status counts after API load', () => {
    expect(service.patients()).toEqual([]);

    service.loadPatients();
    expect(service.loading()).toBe(true);

    const req = httpMock.expectOne(baseUrl);
    req.flush([
      makePatient(1, 'Pending'),
      makePatient(2, 'Checked'),
      makePatient(3, 'Failed'),
    ]);

    expect(service.loading()).toBe(false);
    expect(service.error()).toBeNull();
    expect(service.statusCounts()).toEqual({
      pending: 1,
      checked: 1,
      failed: 1,
      total: 3,
    });
  });

  it('should surface a clear error message when GET /patients fails', () => {
    service.loadPatients();
    const req = httpMock.expectOne(baseUrl);
    req.flush({ message: 'Database unavailable' }, { status: 503, statusText: 'Service Unavailable' });

    expect(service.loading()).toBe(false);
    expect(service.error()).toBe('Database unavailable');
  });

  it('should update statusCounts immediately on create, update, and delete', () => {
    const failedPatient = makePatient(10, 'Failed', 'Bad Age');
    service
      .createPatient({
        name: 'Bad Age',
        age: 150,
        notes: null,
        check_datetime: '2026-11-10T09:30:00',
        blood_group: 'O+',
      })
      .subscribe();

    const postReq = httpMock.expectOne(baseUrl);
    postReq.flush(failedPatient, { status: 201, statusText: 'Created' });
    expect(service.statusCounts().failed).toBe(1);

    const fixedPatient = makePatient(10, 'Checked', 'Fixed Name');
    service
      .updatePatient(10, {
        name: 'Fixed Name',
        age: 40,
        notes: 'Urgent',
        check_datetime: '2026-11-10T09:30:00',
        blood_group: 'O+',
      })
      .subscribe();

    const putReq = httpMock.expectOne(`${baseUrl}/10`);
    putReq.flush(fixedPatient);
    expect(service.statusCounts().failed).toBe(0);
    expect(service.statusCounts().checked).toBe(1);

    service.deletePatient(10).subscribe();
    const delReq = httpMock.expectOne(`${baseUrl}/10`);
    delReq.flush(null, { status: 204, statusText: 'No Content' });
    expect(service.statusCounts().total).toBe(0);

    // deletePatient triggers a list refresh from the API (REQ-FE-015)
    const refreshReq = httpMock.expectOne(baseUrl);
    refreshReq.flush([]);
  });

  it('should persist selected table/card view mode in localStorage', () => {
    service.setViewMode('card');
    expect(service.viewMode()).toBe('card');
    expect(localStorage.getItem('pms_patient_view_mode')).toBe('card');
  });
});
