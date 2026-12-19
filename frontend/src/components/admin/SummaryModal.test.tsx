import { render, screen } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import { SummaryModal } from './SummaryModal';

const exportData = vi.hoisted(() => vi.fn());

vi.mock('../../api/generated/content-items/content-items', () => ({
  useGetApiV1ContentItemsIdSummary: () => ({
    data: {
      data: {
        title: 'T',
        summaryText: 'The overview.\n\n### Main Topics\n\n* A point',
        executiveSummary: 'The overview.',
      },
    },
    isLoading: false,
    error: null,
  }),
}));
vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (key: string) => key, i18n: { language: 'en' } }),
}));
vi.mock('../briefing/ExportMenu', () => ({
  ExportMenu: ({ data }: { data: unknown }) => {
    exportData(data);
    return null;
  },
}));

describe('SummaryModal', () => {
  it('shows the full summary once, with its headings', () => {
    render(<SummaryModal itemId={1} onClose={vi.fn()} />);

    expect(screen.getAllByText('The overview.')).toHaveLength(1);
    expect(screen.getByRole('heading', { name: 'Main Topics' })).toBeInTheDocument();
  });

  it('gives the export no separate opening section', () => {
    render(<SummaryModal itemId={1} onClose={vi.fn()} />);

    expect(exportData).toHaveBeenCalled();
    expect(exportData.mock.lastCall![0]).not.toHaveProperty('metaSummary');
  });
});
