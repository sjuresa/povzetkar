import { describe, it, expect } from 'vitest';
import { asNews, latestNews, type NewsRelease } from './news';

const item = (title: string) => ({ title, desc: `${title} description` });

const RELEASES: NewsRelease[] = [
  { version: '0.23.0', date: '', items: [item('a')] },
  { version: '0.22.0', date: '2026-12-25', items: [item('b'), item('c'), item('d')] },
];

describe('asNews', () => {
  it('passes the releases on', () => {
    expect(asNews(RELEASES)).toBe(RELEASES);
  });

  it('gives no news when the translation is missing', () => {
    // i18next answers a missing key with the key itself
    expect(asNews('system.news')).toEqual([]);
    expect(asNews(undefined)).toEqual([]);
  });
});

describe('latestNews', () => {
  it('takes the newest items across releases', () => {
    expect(latestNews(RELEASES, 3).map(({ title }) => title)).toEqual(['a', 'b', 'c']);
  });

  it('gives what there is when there are fewer', () => {
    expect(latestNews(RELEASES, 10)).toHaveLength(4);
    expect(latestNews([], 3)).toEqual([]);
  });
});
