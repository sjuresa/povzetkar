import { render, screen } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import { SAMPLE_NEWS } from '../../test/newsTranslation';
import type { NewsRelease } from '../../utils/news';
import { NewsSection } from './NewsSection';

const state = vi.hoisted(() => ({ news: [] as NewsRelease[] }));

vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (key: string) => (key === 'system.news' ? state.news : key) }),
}));

describe('NewsSection', () => {
  it('shows the last three news, newest first', () => {
    state.news = SAMPLE_NEWS;
    render(<NewsSection />);

    expect(screen.getByRole('heading', { level: 2 })).toHaveTextContent('landing.news.title');
    expect(screen.getAllByRole('heading', { level: 3 }).map((h) => h.textContent)).toEqual(['News A', 'News B', 'News C']);
    expect(screen.getByText('About C')).toBeInTheDocument();
  });

  it('is not there without news', () => {
    state.news = [];
    const { container } = render(<NewsSection />);

    expect(container).toBeEmptyDOMElement();
  });
});
