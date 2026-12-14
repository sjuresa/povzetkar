import { isAxiosError } from 'axios';
import type { ApiEnvelopeDTO } from '../api/generated/model';

/**
 * The reason the server gave for a failed request, if it sent one. Without it there is only the transport's English
 * text ("Request failed with status code 409"), which is not for the user — show a translated reason instead.
 */
export function apiErrorReason(error: unknown): string | undefined {
  const apiError = isAxiosError<ApiEnvelopeDTO>(error) ? error.response?.data?.error : undefined;
  return apiError?.detail ?? apiError?.title;
}
