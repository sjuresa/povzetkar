import { render, screen } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { describe, it, expect, vi } from 'vitest';
import { ExportMenu } from '../briefing/ExportMenu';

// The real generated hooks: the menu shares the briefing detail's query key, so it sees that query's cached error
describe('ExportMenu with a cached "not found" briefing', () => {
  it('renders instead of throwing the other observer\'s error', async () => {
    const queryClient = new QueryClient({ defaultOptions: { queries: { throwOnError: true, retry: false } } });
    await queryClient
      .query({ queryKey: ['/api/v1/briefings/7'], queryFn: () => Promise.reject(new Error('404')) })
      .catch(() => {});
    vi.spyOn(console, 'error').mockImplementation(() => {});

    render(
      <QueryClientProvider client={queryClient}>
        <ExportMenu data={{ id: 7, uuid: null, title: 'T', topicName: 'A', date: '2026-12-04' }} />
      </QueryClientProvider>
    );

    expect(screen.getByText('briefingDetail.export.button')).toBeInTheDocument();
  });
});
