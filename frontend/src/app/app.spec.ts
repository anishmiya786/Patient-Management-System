import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { App } from './app';
import { routes } from './app.routes';
import { PatientStateService } from './core/state/patient-state.service';

describe('App', () => {
  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [App],
      providers: [provideRouter(routes)],
    }).compileComponents();
  });

  it('should create the app shell with navbar and live status summary', async () => {
    const fixture = TestBed.createComponent(App);
    await fixture.whenStable();
    const compiled = fixture.nativeElement as HTMLElement;

    expect(compiled.querySelector('nav')).toBeTruthy();
    expect(compiled.querySelector('[data-testid="nav-pending-count"]')?.textContent).toContain('5');
    expect(compiled.querySelector('[data-testid="nav-checked-count"]')?.textContent).toContain('4');
    expect(compiled.querySelector('[data-testid="nav-failed-count"]')?.textContent).toContain('3');
  });

  it('should immediately update navbar status summary when shared state changes', async () => {
    const fixture = TestBed.createComponent(App);
    const state = TestBed.inject(PatientStateService);
    await fixture.whenStable();

    state.createPatient({
      name: 'New Demo Patient',
      age: 33,
      notes: null,
      check_datetime: '2026-11-10T10:00:00',
      blood_group: 'O+',
    });
    fixture.detectChanges();
    await fixture.whenStable();

    const compiled = fixture.nativeElement as HTMLElement;
    expect(compiled.querySelector('[data-testid="nav-pending-count"]')?.textContent).toContain('6');
  });
});
