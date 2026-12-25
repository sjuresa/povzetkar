import { render, screen } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import { AxiosError, type AxiosResponse } from 'axios';
import { BriefingDetailPage } from './BriefingDetailPage';
import { useGetApiV1BriefingsId } from '../api/generated/briefings/briefings';

vi.mock('../api/generated/briefings/briefings', () => ({
  useGetApiV1BriefingsId: vi.fn(() => ({ data: undefined, isLoading: false, error: null })),
}));

vi.mock('../components/briefing/ExportMenu', () => ({ ExportMenu: () => null }));

vi.mock('@tanstack/react-router', () => ({
  useParams: () => ({ briefingId: '7' }),
  useNavigate: () => vi.fn(),
  Link: ({ children, to }: { children: React.ReactNode; to: string }) => <a href={to}>{children}</a>,
}));

const httpError = (status: number) =>
  new AxiosError('failed', String(status), undefined, undefined, { status } as AxiosResponse);

type QueryOptions = {
  throwOnError: (error: unknown) => boolean;
  retry: (failureCount: number, error: unknown) => boolean;
};

describe('BriefingDetailPage', () => {
  it('keeps the text that follows an empty heading line', () => {
    vi.mocked(useGetApiV1BriefingsId).mockReturnValueOnce({
      data: { data: { title: 'T', metaSummary: '###\nThe overview.' } },
      isLoading: false,
      error: null,
    } as unknown as ReturnType<typeof useGetApiV1BriefingsId>);

    render(<BriefingDetailPage />);

    expect(screen.getByText('The overview.')).toBeInTheDocument();
  });

  it.each(['# Daily title', '## Daily title'])('drops the leading "%s" heading of an old briefing', (heading) => {
    vi.mocked(useGetApiV1BriefingsId).mockReturnValueOnce({
      data: { data: { title: 'T', metaSummary: `${heading}\n\nThe overview.` } },
      isLoading: false,
      error: null,
    } as unknown as ReturnType<typeof useGetApiV1BriefingsId>);

    render(<BriefingDetailPage />);

    expect(screen.getByText('The overview.')).toBeInTheDocument();
    expect(screen.queryByText('Daily title')).not.toBeInTheDocument();
  });

  it('treats 404 as an answer — the page shows "not found" — and other errors as before', () => {
    render(<BriefingDetailPage />);
    const options = vi.mocked(useGetApiV1BriefingsId).mock.calls[0][1]?.query as unknown as QueryOptions;

    expect(options.throwOnError?.(httpError(404))).toBe(false);
    expect(options.retry(0, httpError(404))).toBe(false);
    expect(options.throwOnError(httpError(500))).toBe(true);
    expect(options.retry(0, httpError(500))).toBe(true);
  });
});
