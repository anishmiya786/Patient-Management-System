import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { RouterTestingHarness } from '@angular/router/testing';
import { environment } from '../../../../environments/environment';
import { routes } from '../../../app.routes';
import { PaginatedPatients, Patient } from '../../../core/models/patient.model';
import { PatientListComponent } from './patient-list.component';

function buildPatients(count: number, offset = 0): Patient[] {
  return Array.from({ length: count }, (_, idx) => ({
    id: offset + idx + 1,
    name: `Patient ${offset + idx + 1}`,
    age: 30 + idx,
    notes: 'Routine check',
    check_datetime: '2026-11-10T09:30:00',
    blood_group: 'O+',
    status: idx % 3 === 0 ? 'Pending' : idx % 3 === 1 ? 'Checked' : 'Failed',
    created_at: '2026-11-10T09:31:12',
    updated_at: '2026-11-10T09:31:12',
  }));
}

function paginated(items: Patient[], total: number, page = 1, per_page = 5): PaginatedPatients {
  return {
    items,
    total,
    page,
    per_page,
    total_pages: total > 0 ? Math.ceil(total / per_page) : 0,
  };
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

  it('should request page 1 (per_page=5) from server and toggle between table and card views', async () => {
    const harness = await RouterTestingHarness.create();
    await harness.navigateByUrl('/patients', PatientListComponent);

    httpMock
      .expectOne(`${baseUrl}?page=1&per_page=5`)
      .flush(paginated(buildPatients(5), 7, 1, 5));
    harness.detectChanges();

    const compiled = harness.routeNativeElement as HTMLElement;
    expect(compiled.querySelectorAll('[data-testid="patients-table"] tbody tr').length).toBe(5);

    const cardBtn = compiled.querySelector('[data-testid="toggle-card-view"]') as HTMLButtonElement;
    cardBtn.click();
    harness.detectChanges();

    expect(compiled.querySelector('[data-testid="patients-cards"]')).toBeTruthy();
    expect(compiled.querySelector('[data-testid="patients-table"]')).toBeNull();
  });

  it('should send server-side search query parameter when user searches', async () => {
    const harness = await RouterTestingHarness.create();
    await harness.navigateByUrl('/patients', PatientListComponent);

    httpMock
      .expectOne(`${baseUrl}?page=1&per_page=5`)
      .flush(paginated(buildPatients(5), 7, 1, 5));
    harness.detectChanges();

    const compiled = harness.routeNativeElement as HTMLElement;
    const searchInput = compiled.querySelector('#patientSearchInput') as HTMLInputElement;
    searchInput.value = 'cardiology';
    searchInput.dispatchEvent(new Event('input'));
    await harness.fixture.whenStable();

    const maya: Patient = {
      id: 6,
      name: 'Maya Gurung',
      age: 56,
      notes: 'Urgent cardiology follow-up',
      check_datetime: '2026-11-10T09:30:00',
      blood_group: 'B+',
      status: 'Checked',
      created_at: '2026-11-10T09:31:12',
      updated_at: '2026-11-10T09:31:12',
    };
    httpMock
      .expectOne(`${baseUrl}?page=1&per_page=5&search=cardiology`)
      .flush(paginated([maya], 1, 1, 5));
    harness.detectChanges();

    const rows = compiled.querySelectorAll('[data-testid="patients-table"] tbody tr');
    expect(rows.length).toBe(1);
    expect(rows[0].textContent).toContain('Maya Gurung');
  });

  it('should display error message and retry server-side fetch on Retry click', async () => {
    const harness = await RouterTestingHarness.create();
    await harness.navigateByUrl('/patients', PatientListComponent);

    httpMock
      .expectOne(`${baseUrl}?page=1&per_page=5`)
      .flush(
        { message: 'Backend temporarily down' },
        { status: 503, statusText: 'Service Unavailable' },
      );
    harness.detectChanges();

    const compiled = harness.routeNativeElement as HTMLElement;
    const alert = compiled.querySelector('.alert-danger');
    expect(alert?.textContent).toContain('Backend temporarily down');

    const retryBtn = alert?.querySelector('button') as HTMLButtonElement;
    retryBtn.click();
    harness.detectChanges();

    httpMock
      .expectOne(`${baseUrl}?page=1&per_page=5`)
      .flush(paginated(buildPatients(2), 2, 1, 5));
    harness.detectChanges();

    expect(compiled.querySelector('.alert-danger')).toBeNull();
    expect(compiled.querySelectorAll('[data-testid="patients-table"] tbody tr').length).toBe(2);
  });
});
