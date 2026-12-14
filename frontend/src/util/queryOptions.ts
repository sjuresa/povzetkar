import { isAxiosError } from 'axios';

const isNotFound = (error: unknown) => isAxiosError(error) && error.response?.status === 404;

/**
 * A missing or foreign resource answers 404 (POV-219, POV-245) — an expected answer the page shows itself,
 * not an error for the boundary and not worth a retry. Other errors keep the global behaviour.
 */
export const notFoundIsAnAnswer = {
  throwOnError: (error: unknown) => !isNotFound(error),
  retry: (failureCount: number, error: unknown) => !isNotFound(error) && failureCount < 1,
};
