import { render, screen } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import { PublicSummaryView } from './PublicSummaryView';

vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (key: string) => key, i18n: { language: 'sl' } }),
}));
vi.mock('react-helmet-async', () => ({ Helmet: () => null }));
vi.mock('../components/layout/PublicHeader', () => ({ PublicHeader: () => null }));

describe('PublicSummaryView', () => {
  it('writes the publication date in the app language', () => {
    render(<PublicSummaryView summary={{ title: 'T', publishedAt: '2026-12-04T12:00:00Z' }} />);

    expect(screen.getByText('4. dec. 2026')).toBeInTheDocument();
  });
});
