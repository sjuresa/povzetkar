import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { AxiosError, AxiosHeaders } from 'axios';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { TriggerOrchestrationModal } from './TriggerOrchestrationModal';

const mutateAsync = vi.hoisted(() => vi.fn());
const toastError = vi.hoisted(() => vi.fn());

vi.mock('../../api/generated/orchestrator/orchestrator', () => ({
  usePostApiV1OrchestratorRun: () => ({ mutateAsync, isPending: false }),
}));
vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (key: string) => key, i18n: { language: 'en' } }),
}));
vi.mock('sonner', () => ({ toast: { error: toastError, success: vi.fn() } }));

function rejection(errorCode?: string) {
  const config = { headers: new AxiosHeaders() };
  return new AxiosError('Request failed', 'ERR_BAD_REQUEST', config, null, {
    status: 409, statusText: '', headers: {}, config, data: errorCode ? { error: { errorCode } } : {},
  });
}

const topic = { id: 1, name: 'Topic' } as never;

describe('TriggerOrchestrationModal', () => {
  beforeEach(() => {
    mutateAsync.mockReset();
    toastError.mockReset();
    vi.spyOn(console, 'error').mockImplementation(() => {});
  });

  it('says briefings are switched off when the server refuses with BRIEFINGS_DISABLED', async () => {
    mutateAsync.mockRejectedValue(rejection('BRIEFINGS_DISABLED'));
    render(<TriggerOrchestrationModal isOpen onClose={vi.fn()} topic={topic} />);

    fireEvent.click(screen.getByText('topics.form.trigger_modal.submit_button'));

    await waitFor(() => expect(toastError).toHaveBeenCalledWith('errors.briefings_disabled'));
  });

  it('shows the generic failure for any other error', async () => {
    mutateAsync.mockRejectedValue(rejection());
    render(<TriggerOrchestrationModal isOpen onClose={vi.fn()} topic={topic} />);

    fireEvent.click(screen.getByText('topics.form.trigger_modal.submit_button'));

    await waitFor(() => expect(toastError).toHaveBeenCalledWith('topics.form.trigger_modal.run_failed'));
  });
});
