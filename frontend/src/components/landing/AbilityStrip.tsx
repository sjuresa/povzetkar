import { useTranslation } from 'react-i18next';
import { ListVideo, BookOpen, Search } from 'lucide-react';

const ABILITIES = [
  { n: 1, Icon: ListVideo },
  { n: 2, Icon: BookOpen },
  { n: 3, Icon: Search },
] as const;

export function AbilityStrip() {
  const { t } = useTranslation();

  return (
    <section className="max-w-6xl mx-auto px-4 sm:px-8 pb-12 md:pb-16">
      <ul className="grid gap-6 sm:grid-cols-3 border-t border-[var(--color-border-subtle)] pt-8">
        {ABILITIES.map(({ n, Icon }) => (
          <li key={n} data-testid="ability" className="flex gap-3">
            <Icon className="w-5 h-5 shrink-0 mt-0.5 text-[var(--color-action-primary)]" strokeWidth={1.5} />
            <div>
              <p className="font-semibold text-[var(--color-text-primary)]">{t(`landing.abilities.a${n}_title`)}</p>
              <p className="text-sm leading-relaxed text-[var(--color-text-secondary)] mt-1">{t(`landing.abilities.a${n}_desc`)}</p>
            </div>
          </li>
        ))}
      </ul>
    </section>
  );
}
