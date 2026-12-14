import { Routes } from '@angular/router';
import { PatientDetailComponent } from './features/patients/patient-detail/patient-detail.component';
import { PatientFormComponent } from './features/patients/patient-form/patient-form.component';
import { PatientListComponent } from './features/patients/patient-list/patient-list.component';

export const routes: Routes = [
  { path: '', redirectTo: 'patients', pathMatch: 'full' },
  { path: 'patients', component: PatientListComponent, title: 'Patients — Patient Management' },
  {
    path: 'patients/new',
    component: PatientFormComponent,
    title: 'New Patient — Patient Management',
  },
  {
    path: 'patients/:id',
    component: PatientDetailComponent,
    title: 'Patient Details — Patient Management',
  },
  {
    path: 'patients/:id/edit',
    component: PatientFormComponent,
    title: 'Edit Patient — Patient Management',
  },
  { path: '**', redirectTo: 'patients' },
];
