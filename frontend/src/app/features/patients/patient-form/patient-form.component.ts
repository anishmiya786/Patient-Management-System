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
  PatientInput,
} from '../../../core/models/patient.model';
import { ToastService } from '../../../core/services/toast.service';
import { PatientStateService } from '../../../core/state/patient-state.service';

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
  // Convert "2026-11-10T09:30:00" -> "2026-11-10T09:30" for <input type="datetime-local">
  return isoString.length >= 16 ? isoString.slice(0, 16) : isoString;
}

function toIso8601Seconds(datetimeLocal: string): string {
  // Convert "2026-11-10T09:30" -> "2026-11-10T09:30:00"
  return datetimeLocal.length === 16 ? `${datetimeLocal}:00` : datetimeLocal;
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
  protected readonly notFound = signal<boolean>(false);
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
        const rawId = params.get('id');
        if (rawId === null) {
          this.editPatientId.set(null);
          this.notFound.set(false);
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
        const existing =
          Number.isInteger(parsedId) && parsedId > 0
            ? this.patientState.getPatientById(parsedId)
            : undefined;

        if (!existing) {
          this.editPatientId.set(parsedId);
          this.notFound.set(true);
          return;
        }

        this.editPatientId.set(existing.id);
        this.notFound.set(false);
        this.form.patchValue({
          name: existing.name,
          age: existing.age,
          notes: existing.notes ?? '',
          check_datetime: toDatetimeLocalValue(existing.check_datetime),
          blood_group: existing.blood_group ?? '',
        });
      });
  }

  protected isInvalid(controlName: 'name' | 'age' | 'check_datetime'): boolean {
    const control = this.form.controls[controlName];
    return control.invalid && (control.touched || this.submitted());
  }

  protected onSubmit(): void {
    this.submitted.set(true);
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

    const currentId = this.editPatientId();
    if (currentId !== null) {
      const updated = this.patientState.updatePatient(currentId, payload);
      if (updated) {
        this.toastService.show(
          `Saved (demo mode) — status: ${updated.status}`,
          updated.status === 'Failed' ? 'danger' : updated.status === 'Checked' ? 'success' : 'warning',
        );
        void this.router.navigate(['/patients', updated.id]);
      }
      return;
    }

    const created = this.patientState.createPatient(payload);
    this.toastService.show(`Saved (demo mode) — status: ${created.status}`, 'warning');
    void this.router.navigate(['/patients', created.id]);
  }
}
