import { render, screen } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import { PublicBriefingView } from './PublicBriefingView';

vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (key: string) => key, i18n: { language: 'en' } }),
}));
vi.mock('react-helmet-async', () => ({ Helmet: () => null }));
vi.mock('../components/layout/PublicHeader', () => ({ PublicHeader: () => null }));

describe('PublicBriefingView', () => {
  it('keeps the text that follows an empty heading line', () => {
    render(<PublicBriefingView briefing={{ title: 'T', metaSummary: '###\nThe overview.' }} />);

    expect(screen.getByText('The overview.')).toBeInTheDocument();
  });

  it.each(['# Daily title', '## Daily title'])('drops the leading "%s" heading of an old briefing', (heading) => {
    render(<PublicBriefingView briefing={{ title: 'T', metaSummary: `${heading}\n\nThe overview.` }} />);

    expect(screen.getByText('The overview.')).toBeInTheDocument();
    expect(screen.queryByText('Daily title')).not.toBeInTheDocument();
  });
});
