import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { environment } from '../../../../environments/environment';
import { routes } from '../../../app.routes';
import { ToastService } from '../../../core/services/toast.service';
import { PatientFormComponent } from './patient-form.component';

describe('PatientFormComponent', () => {
  let httpMock: HttpTestingController;
  const baseUrl = `${environment.apiBaseUrl.replace(/\/+$/, '')}/patients`;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [PatientFormComponent],
      providers: [provideRouter(routes), provideHttpClient(), provideHttpClientTesting()],
    }).compileComponents();

    httpMock = TestBed.inject(HttpTestingController);
  });

  afterEach(() => {
    httpMock.verify();
  });

  it('should not include a status field in the form (REQ-FE-012)', async () => {
    const fixture = TestBed.createComponent(PatientFormComponent);
    fixture.detectChanges();
    await fixture.whenStable();

    const compiled = fixture.nativeElement as HTMLElement;
    expect(compiled.querySelector('[formControlName="status"]')).toBeNull();
  });

  it('should submit business-rule-violating values (age 150) to API and show server status toast', async () => {
    const fixture = TestBed.createComponent(PatientFormComponent);
    const toastService = TestBed.inject(ToastService);
    fixture.detectChanges();

    const component = fixture.componentInstance as unknown as {
      form: { patchValue: (val: Record<string, unknown>) => void };
      onSubmit: () => void;
    };

    component.form.patchValue({
      name: 'J4ne',
      age: 150,
      notes: 'Rule violation test',
      check_datetime: '2026-11-10T09:30',
      blood_group: 'O+',
    });
    component.onSubmit();

    const req = httpMock.expectOne(baseUrl);
    expect(req.request.method).toBe('POST');
    expect(req.request.body).toEqual({
      name: 'J4ne',
      age: 150,
      notes: 'Rule violation test',
      check_datetime: '2026-11-10T09:30:00',
      blood_group: 'O+',
    });

    req.flush(
      {
        id: 1,
        name: 'J4ne',
        age: 150,
        notes: 'Rule violation test',
        check_datetime: '2026-11-10T09:30:00',
        blood_group: 'O+',
        status: 'Failed',
        created_at: '2026-11-10T09:31:12',
        updated_at: '2026-11-10T09:31:12',
      },
      { status: 201, statusText: 'Created' },
    );

    expect(toastService.toasts().some((t) => t.text === 'Saved — status: Failed')).toBe(true);
  });

  it('should display backend 400 validation errors inline on submit failure', async () => {
    const fixture = TestBed.createComponent(PatientFormComponent);
    fixture.detectChanges();

    const component = fixture.componentInstance as unknown as {
      form: { patchValue: (val: Record<string, unknown>) => void };
      onSubmit: () => void;
    };

    component.form.patchValue({
      name: 'Jane Doe',
      age: 42,
      notes: '',
      check_datetime: '2026-11-10T09:30',
      blood_group: 'AB+',
    });
    component.onSubmit();

    const req = httpMock.expectOne(baseUrl);
    req.flush(
      {
        message: 'Validation failed.',
        errors: { blood_group: 'Invalid blood group.' },
      },
      { status: 400, statusText: 'Bad Request' },
    );

    fixture.detectChanges();
    await fixture.whenStable();

    const compiled = fixture.nativeElement as HTMLElement;
    const errorBanner = compiled.querySelector('[data-testid="form-api-error"]');
    expect(errorBanner).toBeTruthy();
    expect(errorBanner?.textContent).toContain('Validation failed.');
    expect(errorBanner?.textContent).toContain('Invalid blood group.');
  });
});
