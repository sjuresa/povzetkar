import { isAxiosError } from 'axios';
import type { ApiEnvelopeDTO } from '../api/generated/model';

/**
 * The reason the server gave for a failed request, if it sent one. Without it there is only the transport's English
 * text ("Request failed with status code 409"), which is not for the user — show a translated reason instead.
 */
/** POV-255: the server refuses a briefing trigger while briefings are switched off. */
export const BRIEFINGS_DISABLED = 'BRIEFINGS_DISABLED';

/** The machine-readable code the server gave for a failed request (e.g. BRIEFINGS_DISABLED), if any. */
export function apiErrorCode(error: unknown): string | undefined {
  const apiError = isAxiosError<ApiEnvelopeDTO>(error) ? error.response?.data?.error : undefined;
  return apiError?.errorCode ?? undefined;
}

export function apiErrorReason(error: unknown): string | undefined {
  const apiError = isAxiosError<ApiEnvelopeDTO>(error) ? error.response?.data?.error : undefined;
  return apiError?.detail ?? apiError?.title;
}
