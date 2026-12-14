import { HttpErrorResponse } from '@angular/common/http';
import { parseApiError } from './api-error.util';

describe('parseApiError', () => {
  it('should return a clear connectivity message for status 0 network errors', () => {
    const err = new HttpErrorResponse({ status: 0, statusText: 'Unknown Error' });
    const parsed = parseApiError(err);

    expect(parsed.status).toBe(0);
    expect(parsed.message).toContain('Unable to connect');
    expect(parsed.fieldErrors).toEqual({});
  });

  it('should extract backend 400 validation message and field errors', () => {
    const err = new HttpErrorResponse({
      status: 400,
      error: {
        message: 'Validation failed.',
        errors: {
          age: "Field 'age' must be an integer.",
          blood_group: 'Invalid blood group.',
        },
      },
    });
    const parsed = parseApiError(err);

    expect(parsed.status).toBe(400);
    expect(parsed.message).toBe('Validation failed.');
    expect(parsed.fieldErrors).toEqual({
      age: "Field 'age' must be an integer.",
      blood_group: 'Invalid blood group.',
    });
  });

  it('should extract backend 404 message', () => {
    const err = new HttpErrorResponse({
      status: 404,
      error: { message: 'Patient with id 99 not found.' },
    });
    const parsed = parseApiError(err);

    expect(parsed.status).toBe(404);
    expect(parsed.message).toBe('Patient with id 99 not found.');
  });

  it('should fall back cleanly on unexpected server errors', () => {
    const err = new HttpErrorResponse({ status: 500, error: null });
    const parsed = parseApiError(err);

    expect(parsed.status).toBe(500);
    expect(parsed.message).toContain('Server error');
  });
});
