import { TestBed } from '@angular/core/testing';
import { PatientStateService } from './patient-state.service';

describe('PatientStateService', () => {
  let service: PatientStateService;

  beforeEach(() => {
    localStorage.clear();
    TestBed.configureTestingModule({});
    service = TestBed.inject(PatientStateService);
    service.resetDemoData();
  });

  it('should initialize with 12 demo patients and accurate status counts', () => {
    expect(service.patients().length).toBe(12);
    expect(service.statusCounts()).toEqual({
      pending: 5,
      checked: 4,
      failed: 3,
      total: 12,
    });
  });

  it('should create, update, and delete patients in demo store and update counts immediately', () => {
    const created = service.createPatient({
      name: 'Test Patient',
      age: 150,
      notes: 'Demo note',
      check_datetime: '2026-11-10T10:00:00',
      blood_group: 'A+',
    });

    expect(created.id).toBe(13);
    expect(service.statusCounts().total).toBe(13);
    expect(service.statusCounts().pending).toBe(6);

    const updated = service.updatePatient(created.id, {
      name: 'Updated Patient',
      age: 40,
      notes: null,
      check_datetime: '2026-11-10T10:00:00',
      blood_group: null,
    });
    expect(updated?.name).toBe('Updated Patient');
    expect(updated?.notes).toBeNull();
    expect(updated?.blood_group).toBeNull();

    const deleted = service.deletePatient(created.id);
    expect(deleted).toBe(true);
    expect(service.statusCounts().total).toBe(12);
  });

  it('should persist selected table/card view mode in localStorage', () => {
    service.setViewMode('card');
    expect(service.viewMode()).toBe('card');
    expect(localStorage.getItem('pms_patient_view_mode')).toBe('card');

    service.setViewMode('table');
    expect(service.viewMode()).toBe('table');
    expect(localStorage.getItem('pms_patient_view_mode')).toBe('table');
  });
});
