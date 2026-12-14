import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { RouterLink, RouterLinkActive } from '@angular/router';
import { NgbCollapse } from '@ng-bootstrap/ng-bootstrap';
import { PatientStateService } from '../../../core/state/patient-state.service';

@Component({
  selector: 'app-navbar',
  standalone: true,
  imports: [RouterLink, RouterLinkActive, NgbCollapse],
  templateUrl: './navbar.component.html',
  styleUrl: './navbar.component.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class NavbarComponent {
  private readonly patientState = inject(PatientStateService);

  protected readonly statusCounts = this.patientState.statusCounts;
  protected readonly isMenuCollapsed = signal<boolean>(true);

  protected toggleMenu(): void {
    this.isMenuCollapsed.update((collapsed) => !collapsed);
  }

  protected closeMenu(): void {
    this.isMenuCollapsed.set(true);
  }
}
