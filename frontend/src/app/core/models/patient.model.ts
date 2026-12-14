export type PatientStatus = 'Pending' | 'Checked' | 'Failed';
export type BloodGroup = 'A+' | 'A-' | 'B+' | 'B-' | 'AB+' | 'AB-' | 'O+' | 'O-';

export const BLOOD_GROUPS: readonly BloodGroup[] = [
  'A+',
  'A-',
  'B+',
  'B-',
  'AB+',
  'AB-',
  'O+',
  'O-',
] as const;

export interface Patient {
  id: number;
  name: string;
  age: number;
  notes: string | null;
  check_datetime: string; // ISO 8601
  blood_group: BloodGroup | null;
  status: PatientStatus; // computed by the server, read-only in the UI
  created_at: string;
  updated_at: string;
}

// What the UI sends on create/update: no id, status or timestamps
export type PatientInput = Pick<
  Patient,
  'name' | 'age' | 'notes' | 'check_datetime' | 'blood_group'
>;

export interface UpsertBatchResult {
  success: Patient[];
  failed: { item: Partial<PatientInput> & { id?: number }; reason: string }[];
}

export interface PaginatedPatients {
  items: Patient[];
  total: number;
  page: number;
  per_page: number;
  total_pages: number;
}

export interface PatientStatusCounts {
  pending: number;
  checked: number;
  failed: number;
  total: number;
}

export type PatientViewMode = 'table' | 'card';

export interface PatientListQuery {
  search: string;
  page: number;
}
