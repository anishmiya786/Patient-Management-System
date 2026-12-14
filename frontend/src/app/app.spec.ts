import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { environment } from '../environments/environment';
import { App } from './app';
import { routes } from './app.routes';
import { Patient } from './core/models/patient.model';
import { PatientStateService } from './core/state/patient-state.service';

const SAMPLE_PATIENTS: Patient[] = [
  {
    id: 1,
    name: 'Jane Doe',
    age: 42,
    notes: 'Urgent follow-up',
    check_datetime: '2026-11-10T09:30:00',
    blood_group: 'AB+',
    status: 'Checked',
    created_at: '2026-11-10T09:31:12',
    updated_at: '2026-11-10T09:31:12',
  },
  {
    id: 2,
    name: 'John Smith',
    age: 35,
    notes: null,
    check_datetime: '2026-11-10T09:30:00',
    blood_group: null,
    status: 'Pending',
    created_at: '2026-11-10T09:31:12',
    updated_at: '2026-11-10T09:31:12',
  },
];

describe('App', () => {
  let httpMock: HttpTestingController;
  const baseUrl = `${environment.apiBaseUrl.replace(/\/+$/, '')}/patients`;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [App],
      providers: [provideRouter(routes), provideHttpClient(), provideHttpClientTesting()],
    }).compileComponents();

    httpMock = TestBed.inject(HttpTestingController);
  });

  afterEach(() => {
    httpMock.verify();
  });

  it('should load patients from API and display live counts in navbar', async () => {
    const fixture = TestBed.createComponent(App);
    fixture.detectChanges();

    const req = httpMock.expectOne(baseUrl);
    req.flush(SAMPLE_PATIENTS);
    fixture.detectChanges();
    await fixture.whenStable();

    const compiled = fixture.nativeElement as HTMLElement;
    expect(compiled.querySelector('[data-testid="nav-pending-count"]')?.textContent).toContain('1');
    expect(compiled.querySelector('[data-testid="nav-checked-count"]')?.textContent).toContain('1');
    expect(compiled.querySelector('[data-testid="nav-failed-count"]')?.textContent).toContain('0');
  });

  it('should immediately update navbar status summary after API create', async () => {
    const fixture = TestBed.createComponent(App);
    const state = TestBed.inject(PatientStateService);
    fixture.detectChanges();

    httpMock.expectOne(baseUrl).flush(SAMPLE_PATIENTS);
    fixture.detectChanges();

    state
      .createPatient({
        name: 'Out of Range',
        age: 150,
        notes: null,
        check_datetime: '2026-11-10T09:30:00',
        blood_group: null,
      })
      .subscribe();

    httpMock.expectOne(baseUrl).flush({
      id: 3,
      name: 'Out of Range',
      age: 150,
      notes: null,
      check_datetime: '2026-11-10T09:30:00',
      blood_group: null,
      status: 'Failed',
      created_at: '2026-11-10T10:00:00',
      updated_at: '2026-11-10T10:00:00',
    });

    fixture.detectChanges();
    await fixture.whenStable();

    const compiled = fixture.nativeElement as HTMLElement;
    expect(compiled.querySelector('[data-testid="nav-failed-count"]')?.textContent).toContain('1');
  });
});
