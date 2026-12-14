import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { describe, it, expect, vi } from 'vitest';
import { AxiosError, type AxiosResponse } from 'axios';
import { toast } from 'sonner';
import { TopicList } from './TopicList';
import { deleteApiV1TopicsId } from '../../api/generated/topics/topics';

// Keeps the interpolated reason visible, which the global mock drops
vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string, options?: { message?: string }) => (options?.message ? `${key}: ${options.message}` : key),
    i18n: { language: 'en' },
  }),
}));
vi.mock('sonner', () => ({ toast: { error: vi.fn(), success: vi.fn() } }));
vi.mock('../../components/topics/TriggerOrchestrationModal', () => ({ TriggerOrchestrationModal: () => null }));
vi.mock('../../api/generated/topics/topics', () => ({
  useGetApiV1Topics: () => ({ data: { data: { items: [{ id: 1, name: 'A', version: 1 }] } }, isLoading: false }),
  deleteApiV1TopicsId: vi.fn(),
}));

const refused = (data: unknown) =>
  new AxiosError('Request failed with status code 409', 'ERR_BAD_REQUEST', undefined, undefined, {
    status: 409,
    data,
  } as AxiosResponse);

describe('TopicList', () => {
  it.each([
    ['the reason the server gave', { error: { detail: 'Topic is in use' } }, 'Topic is in use'],
    ['a translated reason when there is none', '', 'common.unknownError'],
  ])('explains a failed deletion with %s', async (_, body, reason) => {
    vi.spyOn(globalThis, 'confirm').mockReturnValue(true);
    vi.mocked(deleteApiV1TopicsId).mockRejectedValue(refused(body));
    render(
      <QueryClientProvider client={new QueryClient()}>
        <TopicList />
      </QueryClientProvider>
    );

    fireEvent.click(screen.getByTitle('common.delete'));

    await waitFor(() => expect(toast.error).toHaveBeenCalledWith(`topics.list.delete_failed: ${reason}`));
  });
});
