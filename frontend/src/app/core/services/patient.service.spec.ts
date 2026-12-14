import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { environment } from '../../../environments/environment';
import { Patient, PatientInput } from '../models/patient.model';
import { PatientService } from './patient.service';

const MOCK_PATIENT: Patient = {
  id: 12,
  name: 'Jane Doe',
  age: 42,
  notes: 'Urgent follow-up',
  check_datetime: '2026-11-10T09:30:00',
  blood_group: 'AB+',
  status: 'Checked',
  created_at: '2026-11-10T09:31:12',
  updated_at: '2026-11-10T09:31:12',
};

describe('PatientService', () => {
  let service: PatientService;
  let httpMock: HttpTestingController;
  const baseUrl = `${environment.apiBaseUrl.replace(/\/+$/, '')}/patients`;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    service = TestBed.inject(PatientService);
    httpMock = TestBed.inject(HttpTestingController);
  });

  afterEach(() => {
    httpMock.verify();
  });

  it('should GET all patients from environment apiBaseUrl', () => {
    let result: Patient[] | undefined;
    service.getPatients().subscribe((res) => (result = res));

    const req = httpMock.expectOne(baseUrl);
    expect(req.request.method).toBe('GET');
    req.flush([MOCK_PATIENT]);

    expect(result).toEqual([MOCK_PATIENT]);
  });

  it('should GET paginated and filtered patients using query parameters', () => {
    let paginatedTotal = 0;
    service
      .getPatientsPaginated({ search: 'jane', page: 2, per_page: 5 })
      .subscribe((res) => (paginatedTotal = res.total));

    const req = httpMock.expectOne(`${baseUrl}?page=2&per_page=5&search=jane`);
    expect(req.request.method).toBe('GET');
    req.flush({
      items: [MOCK_PATIENT],
      total: 6,
      page: 2,
      per_page: 5,
      total_pages: 2,
    });

    expect(paginatedTotal).toBe(6);
  });

  it('should GET, POST, PUT, and DELETE individual patients', () => {
    const input: PatientInput = {
      name: 'Jane Doe',
      age: 42,
      notes: 'Urgent follow-up',
      check_datetime: '2026-11-10T09:30:00',
      blood_group: 'AB+',
    };

    service.getPatient(12).subscribe((res) => expect(res).toEqual(MOCK_PATIENT));
    const getReq = httpMock.expectOne(`${baseUrl}/12`);
    expect(getReq.request.method).toBe('GET');
    getReq.flush(MOCK_PATIENT);

    service.createPatient(input).subscribe((res) => expect(res).toEqual(MOCK_PATIENT));
    const postReq = httpMock.expectOne(baseUrl);
    expect(postReq.request.method).toBe('POST');
    expect(postReq.request.body).toEqual(input);
    postReq.flush(MOCK_PATIENT);

    service.updatePatient(12, input).subscribe((res) => expect(res).toEqual(MOCK_PATIENT));
    const putReq = httpMock.expectOne(`${baseUrl}/12`);
    expect(putReq.request.method).toBe('PUT');
    expect(putReq.request.body).toEqual(input);
    putReq.flush(MOCK_PATIENT);

    let deleted = false;
    service.deletePatient(12).subscribe(() => (deleted = true));
    const delReq = httpMock.expectOne(`${baseUrl}/12`);
    expect(delReq.request.method).toBe('DELETE');
    delReq.flush(null, { status: 204, statusText: 'No Content' });
    expect(deleted).toBe(true);
  });
});
