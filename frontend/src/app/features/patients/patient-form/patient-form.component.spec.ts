import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { routes } from '../../../app.routes';
import { PatientFormComponent } from './patient-form.component';

describe('PatientFormComponent', () => {
  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [PatientFormComponent],
      providers: [provideRouter(routes)],
    }).compileComponents();
  });

  it('should not include a status field in the form (REQ-FE-012)', async () => {
    const fixture = TestBed.createComponent(PatientFormComponent);
    fixture.detectChanges();
    await fixture.whenStable();

    const compiled = fixture.nativeElement as HTMLElement;
    expect(compiled.querySelector('[formControlName="status"]')).toBeNull();
    expect(compiled.querySelector('#nameInput')).toBeTruthy();
    expect(compiled.querySelector('#ageInput')).toBeTruthy();
    expect(compiled.querySelector('#checkDatetimeInput')).toBeTruthy();
    expect(compiled.querySelector('#bloodGroupSelect')).toBeTruthy();
    expect(compiled.querySelector('#notesInput')).toBeTruthy();
  });

  it('should allow business-rule-violating values like age 150 on the client (REQ-FE-013)', async () => {
    const fixture = TestBed.createComponent(PatientFormComponent);
    fixture.detectChanges();
    await fixture.whenStable();

    const component = fixture.componentInstance as unknown as {
      form: {
        patchValue: (val: Record<string, unknown>) => void;
        valid: boolean;
      };
    };

    component.form.patchValue({
      name: 'J4ne',
      age: 150,
      notes: 'Out of range age should still be submittable',
      check_datetime: '2099-01-01T10:00',
      blood_group: 'O+',
    });

    expect(component.form.valid).toBe(true);
  });

  it('should reject missing required fields or non-integer age', async () => {
    const fixture = TestBed.createComponent(PatientFormComponent);
    fixture.detectChanges();
    await fixture.whenStable();

    const component = fixture.componentInstance as unknown as {
      form: {
        patchValue: (val: Record<string, unknown>) => void;
        valid: boolean;
      };
    };

    component.form.patchValue({
      name: 'Jane Doe',
      age: 42.5,
      check_datetime: '2026-11-10T09:30',
    });

    expect(component.form.valid).toBe(false);
  });
});
