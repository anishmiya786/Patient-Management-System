import { HttpErrorResponse } from '@angular/common/http';

export interface ParsedApiError {
  status: number;
  message: string;
  fieldErrors: Record<string, string>;
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}

/**
 * Extracts a clean, user-friendly error structure from Angular HttpErrorResponse
 * matching the Flask backend error contract: {"message": "...", "errors": {...}}.
 */
export function parseApiError(error: unknown, fallbackMessage = 'An unexpected error occurred.'): ParsedApiError {
  if (!(error instanceof HttpErrorResponse)) {
    if (error instanceof Error && error.message.trim().length > 0) {
      return { status: 0, message: error.message, fieldErrors: {} };
    }
    return { status: 0, message: fallbackMessage, fieldErrors: {} };
  }

  if (error.status === 0) {
    return {
      status: 0,
      message: 'Unable to connect to the backend server. Please verify the API is running and try again.',
      fieldErrors: {},
    };
  }

  let message = fallbackMessage;
  const fieldErrors: Record<string, string> = {};

  if (isRecord(error.error)) {
    const rawMessage = error.error['message'];
    if (typeof rawMessage === 'string' && rawMessage.trim().length > 0) {
      message = rawMessage.trim();
    }

    const rawErrors = error.error['errors'];
    if (isRecord(rawErrors)) {
      for (const [key, val] of Object.entries(rawErrors)) {
        if (typeof val === 'string' && val.trim().length > 0) {
          fieldErrors[key] = val.trim();
        }
      }
    }
  } else if (typeof error.error === 'string' && error.error.trim().length > 0) {
    message = error.error.trim();
  } else if (error.status === 404) {
    message = 'The requested patient was not found.';
  } else if (error.status >= 500) {
    message = 'Server error occurred. Please try again later.';
  }

  return {
    status: error.status,
    message,
    fieldErrors,
  };
}
