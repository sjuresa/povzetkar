import { useTranslation } from 'react-i18next';
import { asNews, latestNews } from '../../utils/news';

const SHOWN = 3;

/** The last news from `system.news`; the whole list is in the "About Povzetkar" dialog of the app. */
export function NewsSection() {
  const { t } = useTranslation();
  const news = latestNews(asNews(t('system.news', { returnObjects: true })), SHOWN);

  if (news.length === 0) return null;

  return (
    <section className="max-w-6xl mx-auto px-4 sm:px-8 pt-12 md:pt-16">
      <h2 className="text-3xl sm:text-4xl font-bold tracking-tight text-[var(--color-text-primary)] mb-10">
        {t('landing.news.title')}
      </h2>
      <ul className="grid gap-4 md:grid-cols-3">
        {news.map(({ title, desc }) => (
          <li
            key={title}
            className="rounded-xl md:rounded-[28px] border border-[var(--color-border-subtle)] bg-[var(--color-background-alt)] p-6 space-y-3"
          >
            <h3 className="text-lg font-semibold text-[var(--color-text-primary)]">{title}</h3>
            <p className="text-sm leading-relaxed text-[var(--color-text-secondary)]">{desc}</p>
          </li>
        ))}
      </ul>
    </section>
  );
}
