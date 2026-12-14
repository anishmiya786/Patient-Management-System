import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { ActivatedRoute, convertToParamMap, provideRouter } from '@angular/router';
import { of } from 'rxjs';
import { environment } from '../../../../environments/environment';
import { routes } from '../../../app.routes';
import { PatientDetailComponent } from './patient-detail.component';

describe('PatientDetailComponent', () => {
  let httpMock: HttpTestingController;
  const baseUrl = `${environment.apiBaseUrl.replace(/\/+$/, '')}/patients`;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [PatientDetailComponent],
      providers: [
        provideRouter(routes),
        provideHttpClient(),
        provideHttpClientTesting(),
        {
          provide: ActivatedRoute,
          useValue: { paramMap: of(convertToParamMap({ id: '42' })) },
        },
      ],
    }).compileComponents();

    httpMock = TestBed.inject(HttpTestingController);
  });

  afterEach(() => {
    httpMock.verify();
  });

  it('should display friendly 404 state with backend error message', async () => {
    const fixture = TestBed.createComponent(PatientDetailComponent);
    fixture.detectChanges();

    httpMock
      .expectOne(`${baseUrl}/42`)
      .flush({ message: 'Patient with id 42 not found.' }, { status: 404, statusText: 'Not Found' });
    fixture.detectChanges();
    await fixture.whenStable();

    const compiled = fixture.nativeElement as HTMLElement;
    const notFound = compiled.querySelector('[data-testid="patient-not-found"]');
    expect(notFound).toBeTruthy();
    expect(notFound?.textContent).toContain('Patient with id 42 not found.');
  });

  it('should display error banner with Retry on non-404 API failure', async () => {
    const fixture = TestBed.createComponent(PatientDetailComponent);
    fixture.detectChanges();

    httpMock
      .expectOne(`${baseUrl}/42`)
      .flush({ message: 'Internal server error' }, { status: 500, statusText: 'Server Error' });
    fixture.detectChanges();
    await fixture.whenStable();

    const compiled = fixture.nativeElement as HTMLElement;
    const errorBox = compiled.querySelector('[data-testid="patient-detail-error"]');
    expect(errorBox).toBeTruthy();
    expect(errorBox?.textContent).toContain('Internal server error');

    const retryBtn = errorBox?.querySelector('button') as HTMLButtonElement;
    retryBtn.click();
    fixture.detectChanges();

    httpMock.expectOne(`${baseUrl}/42`).flush({
      id: 42,
      name: 'Jane Doe',
      age: 42,
      notes: 'Urgent',
      check_datetime: '2026-11-10T09:30:00',
      blood_group: 'AB+',
      status: 'Checked',
      created_at: '2026-11-10T09:31:12',
      updated_at: '2026-11-10T09:31:12',
    });
    fixture.detectChanges();
    await fixture.whenStable();

    expect(compiled.textContent).toContain('Jane Doe');
  });
});
