import { Injectable, signal } from '@angular/core';

export type ToastVariant = 'success' | 'warning' | 'danger' | 'info';

export interface ToastMessage {
  id: number;
  text: string;
  variant: ToastVariant;
  delayMs: number;
}

@Injectable({ providedIn: 'root' })
export class ToastService {
  private nextId = 1;
  private readonly _toasts = signal<ToastMessage[]>([]);

  readonly toasts = this._toasts.asReadonly();

  show(text: string, variant: ToastVariant = 'info', delayMs = 4500): void {
    const toast: ToastMessage = {
      id: this.nextId++,
      text,
      variant,
      delayMs,
    };
    this._toasts.update((list) => [...list, toast]);
  }

  dismiss(id: number): void {
    this._toasts.update((list) => list.filter((item) => item.id !== id));
  }

  clear(): void {
    this._toasts.set([]);
  }
}
