import { AxiosError, AxiosHeaders } from 'axios';
import { describe, expect, it } from 'vitest';
import { apiErrorCode, apiErrorReason, BRIEFINGS_DISABLED } from './apiError';

function axiosError(status: number, error: Record<string, unknown> | undefined) {
  const config = { headers: new AxiosHeaders() };
  return new AxiosError('Request failed', 'ERR_BAD_REQUEST', config, null, {
    status, statusText: '', headers: {}, config, data: error ? { error } : {},
  });
}

describe('apiErrorCode', () => {
  it('returns the server error code', () => {
    expect(apiErrorCode(axiosError(409, { errorCode: BRIEFINGS_DISABLED, detail: 'Briefings are switched off.' })))
      .toBe(BRIEFINGS_DISABLED);
  });

  it('is undefined without one', () => {
    expect(apiErrorCode(axiosError(500, undefined))).toBeUndefined();
    expect(apiErrorCode(new Error('network'))).toBeUndefined();
  });

  it('leaves apiErrorReason unchanged', () => {
    expect(apiErrorReason(axiosError(409, { errorCode: 'X', detail: 'the detail' }))).toBe('the detail');
  });
});
