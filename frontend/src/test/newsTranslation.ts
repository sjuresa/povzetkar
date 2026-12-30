import type { NewsRelease } from '../utils/news';

export const SAMPLE_NEWS: NewsRelease[] = [
  { version: '0.23.0', date: '', items: [{ title: 'News A', desc: 'About A' }] },
  {
    version: '0.22.0',
    date: '2026-12-25',
    items: [
      { title: 'News B', desc: 'About B' },
      { title: 'News C', desc: 'About C' },
      { title: 'News D', desc: 'About D' },
    ],
  },
];

/** The react-i18next mock of test/setup.ts, except that `system.news` returns the given releases. */
export const translationWithNews = (news: NewsRelease[]) => ({
  useTranslation: () => ({
    t: (key: string) => (key === 'system.news' ? news : key),
    i18n: { changeLanguage: () => Promise.resolve(), language: 'en' },
  }),
});
