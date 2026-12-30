import { render, screen, within } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import { SystemMetadata } from './SystemMetadata';

vi.mock('react-i18next', async () => {
  const { SAMPLE_NEWS, translationWithNews } = await import('../../test/newsTranslation');
  return translationWithNews(SAMPLE_NEWS);
});

vi.mock('../../hooks/useSystemMetadata', () => ({
  useSystemMetadata: () => ({ data: { version: '0.20.0', status: 'ACTIVE_EVOLUTION' }, isLoading: false }),
}));

describe('SystemMetadata', () => {
  it('shows the news by release, with a date only for a published one', () => {
    render(<SystemMetadata isOpen onClose={vi.fn()} />);

    const releases = screen.getAllByTestId('news-release');
    expect(releases.map((release) => release.querySelector('h4')?.textContent)).toEqual(['0.23.0', '0.22.0 · Dec 25, 2026']);
    expect(within(releases[1]).getAllByRole('heading', { level: 5 }).map((h) => h.textContent)).toEqual([
      'News B',
      'News C',
      'News D',
    ]);
    expect(within(releases[1]).getByText('About D')).toBeInTheDocument();
  });

  it('offers only the changelog and roadmap tabs', () => {
    render(<SystemMetadata isOpen onClose={vi.fn()} initialTab="roadmap" />);

    const tabs = screen.getAllByRole('tab');
    expect(tabs.map((tab) => tab.id)).toEqual(['tab-changelog', 'tab-roadmap']);
    expect(screen.getByRole('tab', { selected: true })).toHaveAttribute('id', 'tab-roadmap');
    expect(document.getElementById('tab-wisdom')).toBeNull();
  });
});
