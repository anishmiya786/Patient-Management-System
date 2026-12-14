import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { routes } from '../../../app.routes';
import { PatientStateService } from '../../../core/state/patient-state.service';
import { PatientListComponent } from './patient-list.component';

describe('PatientListComponent', () => {
  beforeEach(async () => {
    localStorage.clear();
    await TestBed.configureTestingModule({
      imports: [PatientListComponent],
      providers: [provideRouter(routes)],
    }).compileComponents();

    TestBed.inject(PatientStateService).resetDemoData();
  });

  it('should display 5 patients on page 1 in table layout by default', async () => {
    const fixture = TestBed.createComponent(PatientListComponent);
    fixture.detectChanges();
    await fixture.whenStable();

    const compiled = fixture.nativeElement as HTMLElement;
    const rows = compiled.querySelectorAll('[data-testid="patients-table"] tbody tr');
    expect(rows.length).toBe(5);
  });

  it('should toggle between table and card layouts', async () => {
    const fixture = TestBed.createComponent(PatientListComponent);
    fixture.detectChanges();
    await fixture.whenStable();

    const compiled = fixture.nativeElement as HTMLElement;
    const cardBtn = compiled.querySelector('[data-testid="toggle-card-view"]') as HTMLButtonElement;
    cardBtn.click();
    fixture.detectChanges();
    await fixture.whenStable();

    expect(compiled.querySelector('[data-testid="patients-cards"]')).toBeTruthy();
    expect(compiled.querySelector('[data-testid="patients-table"]')).toBeNull();
  });

  it('should filter patients by name or notes', async () => {
    const fixture = TestBed.createComponent(PatientListComponent);
    fixture.detectChanges();
    await fixture.whenStable();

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
});
