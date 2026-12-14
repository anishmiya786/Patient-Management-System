import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { environment } from '../../../../environments/environment';
import { routes } from '../../../app.routes';
import { Patient } from '../../../core/models/patient.model';
import { PatientListComponent } from './patient-list.component';

function buildPatients(count: number): Patient[] {
  return Array.from({ length: count }, (_, idx) => ({
    id: idx + 1,
    name: idx === 5 ? 'Maya Gurung' : `Patient ${idx + 1}`,
    age: 30 + idx,
    notes: idx === 5 ? 'Urgent cardiology follow-up' : 'Routine check',
    check_datetime: '2026-11-10T09:30:00',
    blood_group: 'O+',
    status: idx % 3 === 0 ? 'Pending' : idx % 3 === 1 ? 'Checked' : 'Failed',
    created_at: '2026-11-10T09:31:12',
    updated_at: '2026-11-10T09:31:12',
  }));
}

describe('PatientListComponent', () => {
  let httpMock: HttpTestingController;
  const baseUrl = `${environment.apiBaseUrl.replace(/\/+$/, '')}/patients`;

  beforeEach(async () => {
    localStorage.clear();
    await TestBed.configureTestingModule({
      imports: [PatientListComponent],
      providers: [provideRouter(routes), provideHttpClient(), provideHttpClientTesting()],
    }).compileComponents();

    httpMock = TestBed.inject(HttpTestingController);
  });

  afterEach(() => {
    httpMock.verify();
  });

  it('should display 5 patients on page 1 from API and toggle between table and cards', async () => {
    const fixture = TestBed.createComponent(PatientListComponent);
    fixture.detectChanges();

    httpMock.expectOne(baseUrl).flush(buildPatients(7));
    fixture.detectChanges();
    await fixture.whenStable();

    const compiled = fixture.nativeElement as HTMLElement;
    expect(compiled.querySelectorAll('[data-testid="patients-table"] tbody tr').length).toBe(5);

    const cardBtn = compiled.querySelector('[data-testid="toggle-card-view"]') as HTMLButtonElement;
    cardBtn.click();
    fixture.detectChanges();

    expect(compiled.querySelector('[data-testid="patients-cards"]')).toBeTruthy();
    expect(compiled.querySelector('[data-testid="patients-table"]')).toBeNull();
  });

  it('should filter patients by name or notes', async () => {
    const fixture = TestBed.createComponent(PatientListComponent);
    fixture.detectChanges();

    httpMock.expectOne(baseUrl).flush(buildPatients(7));
    fixture.detectChanges();

    const compiled = fixture.nativeElement as HTMLElement;
    const searchInput = compiled.querySelector('#patientSearchInput') as HTMLInputElement;
    searchInput.value = 'cardiology';
    searchInput.dispatchEvent(new Event('input'));
    fixture.detectChanges();
    await fixture.whenStable();

    const rows = compiled.querySelectorAll('[data-testid="patients-table"] tbody tr');
    expect(rows.length).toBe(1);
    expect(rows[0].textContent).toContain('Maya Gurung');
  });

  it('should display error message and allow retry when GET /patients fails', async () => {
    const fixture = TestBed.createComponent(PatientListComponent);
    fixture.detectChanges();

    httpMock
      .expectOne(baseUrl)
      .flush({ message: 'Backend temporarily down' }, { status: 503, statusText: 'Service Unavailable' });
    fixture.detectChanges();
    await fixture.whenStable();

    const compiled = fixture.nativeElement as HTMLElement;
    const alert = compiled.querySelector('.alert-danger');
    expect(alert?.textContent).toContain('Backend temporarily down');

    const retryBtn = alert?.querySelector('button') as HTMLButtonElement;
    retryBtn.click();
    fixture.detectChanges();

    httpMock.expectOne(baseUrl).flush(buildPatients(2));
    fixture.detectChanges();
    await fixture.whenStable();

    expect(compiled.querySelector('.alert-danger')).toBeNull();
    expect(compiled.querySelectorAll('[data-testid="patients-table"] tbody tr').length).toBe(2);
  });
});
