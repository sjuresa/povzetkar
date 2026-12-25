import { render } from '@testing-library/react';
import { AxiosError, AxiosHeaders } from 'axios';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { AdminJobsTable } from './AdminJobsTable';

const toastError = vi.hoisted(() => vi.fn());
const restartOptions = vi.hoisted(() => ({ current: undefined as undefined | { mutation: { onError: (e: unknown) => void } } }));

vi.mock('../../api/generated/admin/admin', () => ({
  getGetApiV1AdminJobsQueryKey: () => ['jobs'],
  usePostApiV1AdminJobsIdRestart: (options: { mutation: { onError: (e: unknown) => void } }) => {
    restartOptions.current = options;
    return { mutate: vi.fn(), isPending: false };
  },
}));
vi.mock('@tanstack/react-query', () => ({ useQueryClient: () => ({ invalidateQueries: vi.fn() }) }));
vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (key: string) => key, i18n: { language: 'en' } }),
}));
vi.mock('sonner', () => ({ toast: { error: toastError, success: vi.fn() } }));
vi.mock('./JobAuditModal', () => ({ JobAuditModal: () => null }));

function rejection(errorCode?: string) {
  const config = { headers: new AxiosHeaders() };
  return new AxiosError('Request failed', 'ERR_BAD_REQUEST', config, null, {
    status: 409, statusText: '', headers: {}, config, data: errorCode ? { error: { errorCode } } : {},
  });
}

describe('AdminJobsTable restart', () => {
  beforeEach(() => toastError.mockReset());

  it('says briefings are switched off for BRIEFINGS_DISABLED', () => {
    render(<AdminJobsTable jobs={[]} sort="startedAt,desc" onSortChange={vi.fn()} />);

    restartOptions.current!.mutation.onError(rejection('BRIEFINGS_DISABLED'));

    expect(toastError).toHaveBeenCalledWith('errors.briefings_disabled');
  });

  it('keeps the generic text for other failures', () => {
    render(<AdminJobsTable jobs={[]} sort="startedAt,desc" onSortChange={vi.fn()} />);

    restartOptions.current!.mutation.onError(rejection());

    expect(toastError).toHaveBeenCalledWith('admin.jobs.toast.restart_failed');
  });
});
