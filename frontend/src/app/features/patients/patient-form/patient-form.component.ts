import {
  ChangeDetectionStrategy,
  Component,
  DestroyRef,
  OnInit,
  computed,
  inject,
  signal,
} from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import {
  AbstractControl,
  FormBuilder,
  ReactiveFormsModule,
  ValidationErrors,
  Validators,
} from '@angular/forms';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import {
  BLOOD_GROUPS,
  BloodGroup,
  Patient,
  PatientInput,
  PatientStatus,
} from '../../../core/models/patient.model';
import { ToastService, ToastVariant } from '../../../core/services/toast.service';
import { PatientStateService } from '../../../core/state/patient-state.service';
import { parseApiError } from '../../../core/utils/api-error.util';

/**
 * Type-only integer validator (REQ-FE-013).
 * Intentionally does NOT check 0..120 range — age rules belong exclusively to the backend.
 */
function integerValidator(control: AbstractControl): ValidationErrors | null {
  const value: unknown = control.value;
  if (value === null || value === '' || value === undefined) {
    return null;
  }
  const numeric = Number(value);
  return Number.isInteger(numeric) ? null : { notInteger: true };
}

function toDatetimeLocalValue(isoString: string): string {
  return isoString.length >= 16 ? isoString.slice(0, 16) : isoString;
}

function toIso8601Seconds(datetimeLocal: string): string {
  return datetimeLocal.length === 16 ? `${datetimeLocal}:00` : datetimeLocal;
}

function toastVariantForStatus(status: PatientStatus): ToastVariant {
  if (status === 'Checked') {
    return 'success';
  }
  if (status === 'Failed') {
    return 'danger';
  }
  return 'warning';
}

@Component({
  selector: 'app-patient-form',
  standalone: true,
  imports: [ReactiveFormsModule, RouterLink],
  templateUrl: './patient-form.component.html',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PatientFormComponent implements OnInit {
  private readonly fb = inject(FormBuilder);
  private readonly patientState = inject(PatientStateService);
  private readonly toastService = inject(ToastService);
  private readonly route = inject(ActivatedRoute);
  private readonly router = inject(Router);
  private readonly destroyRef = inject(DestroyRef);

  protected readonly bloodGroups = BLOOD_GROUPS;
  protected readonly editPatientId = signal<number | null>(null);
  protected readonly loading = signal<boolean>(false);
  protected readonly saving = signal<boolean>(false);
  protected readonly notFound = signal<boolean>(false);
  protected readonly loadError = signal<string | null>(null);
  protected readonly submitError = signal<string | null>(null);
  protected readonly fieldErrorEntries = signal<[string, string][]>([]);
  protected readonly submitted = signal<boolean>(false);

  protected readonly isEditMode = computed<boolean>(() => this.editPatientId() !== null);

  // Reactive Form with exact 5 API input fields — intentionally NO status field (REQ-FE-012)
  protected readonly form = this.fb.group({
    name: this.fb.control<string>('', {
      nonNullable: true,
      validators: [Validators.required],
    }),
    age: this.fb.control<number | null>(null, {
      validators: [Validators.required, integerValidator],
    }),
    notes: this.fb.control<string>('', { nonNullable: true }),
    check_datetime: this.fb.control<string>('', {
      nonNullable: true,
      validators: [Validators.required],
    }),
    blood_group: this.fb.control<BloodGroup | ''>('', { nonNullable: true }),
  });

  ngOnInit(): void {
    this.route.paramMap
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe((params) => {
        this.submitError.set(null);
        this.fieldErrorEntries.set([]);
        this.submitted.set(false);

        const rawId = params.get('id');
        if (rawId === null) {
          this.editPatientId.set(null);
          this.notFound.set(false);
          this.loadError.set(null);
          this.loading.set(false);
          this.form.reset({
            name: '',
            age: null,
            notes: '',
            check_datetime: toDatetimeLocalValue(new Date().toISOString().slice(0, 19)),
            blood_group: '',
          });
          return;
        }

        const parsedId = Number(rawId);
        if (!Number.isInteger(parsedId) || parsedId <= 0) {
          this.editPatientId.set(null);
          this.notFound.set(true);
          this.loadError.set(null);
          this.loading.set(false);
          return;
        }

        this.editPatientId.set(parsedId);
        this.loadPatientForEdit(parsedId);
      });
  }

  protected onRetryLoad(): void {
    const id = this.editPatientId();
    if (id !== null) {
      this.loadPatientForEdit(id);
    }
  }

  protected isInvalid(controlName: 'name' | 'age' | 'check_datetime'): boolean {
    const control = this.form.controls[controlName];
    return control.invalid && (control.touched || this.submitted());
  }

  protected onSubmit(): void {
    if (this.saving()) {
      return;
    }

    this.submitted.set(true);
    this.submitError.set(null);
    this.fieldErrorEntries.set([]);

    if (this.form.invalid) {
      this.form.markAllAsTouched();
      return;
    }

    const raw = this.form.getRawValue();
    if (raw.age === null) {
      return;
    }

    const payload: PatientInput = {
      name: raw.name,
      age: Number(raw.age),
      notes: raw.notes.trim().length > 0 ? raw.notes : null,
      check_datetime: toIso8601Seconds(raw.check_datetime),
      blood_group: raw.blood_group === '' ? null : raw.blood_group,
    };

    this.saving.set(true);
    const currentId = this.editPatientId();
    const request$ =
      currentId !== null
        ? this.patientState.updatePatient(currentId, payload)
        : this.patientState.createPatient(payload);

    request$.pipe(takeUntilDestroyed(this.destroyRef)).subscribe({
      next: (saved: Patient) => {
        this.saving.set(false);
        this.toastService.show(
          `Saved — status: ${saved.status}`,
          toastVariantForStatus(saved.status),
        );
        void this.router.navigate(['/patients', saved.id]);
      },
      error: (err: unknown) => {
        this.saving.set(false);
        const parsed = parseApiError(err, 'Failed to save patient.');
        this.submitError.set(parsed.message);
        this.fieldErrorEntries.set(Object.entries(parsed.fieldErrors));
        this.toastService.show(parsed.message, 'danger');
      },
    });
  }

  private loadPatientForEdit(id: number): void {
    this.loading.set(true);
    this.notFound.set(false);
    this.loadError.set(null);

    this.patientState
      .getPatient(id)
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: (existing) => {
          this.form.patchValue({
            name: existing.name,
            age: existing.age,
            notes: existing.notes ?? '',
            check_datetime: toDatetimeLocalValue(existing.check_datetime),
            blood_group: existing.blood_group ?? '',
          });
          this.loading.set(false);
        },
        error: (err: unknown) => {
          const parsed = parseApiError(err, 'Failed to load patient for editing.');
          this.loading.set(false);
          if (parsed.status === 404) {
            this.notFound.set(true);
          } else {
            this.loadError.set(parsed.message);
          }
        },
      });
  }
}
