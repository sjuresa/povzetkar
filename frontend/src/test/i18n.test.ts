import { describe, it, expect } from 'vitest';
import i18next from 'i18next';
import en from '../../public/locales/en.json';
import sl from '../../public/locales/sl.json';

describe('i18n JSON structure', () => {
  const getKeys = (obj: Record<string, unknown>, prefix = ''): string[] => {
    return Object.keys(obj).reduce((res: string[], el) => {
      const val = obj[el];
      if (typeof val === 'object' && val !== null && !Array.isArray(val)) {
        return [...res, ...getKeys(val as Record<string, unknown>, prefix + el + '.')];
      }
      return [...res, prefix + el];
    }, []);
  };

  const enKeys = getKeys(en as Record<string, unknown>);
  const slKeys = getKeys(sl as Record<string, unknown>);

  // Strip CLDR plural suffixes so each locale can define only the forms
  // its language requires without failing the parity check.
  const pluralSuffix = /_(zero|one|two|few|many|other)$/;
  const normalise = (keys: string[]) =>
    [...new Set(keys.map(k => k.replace(pluralSuffix, '')))].sort((a, b) => a.localeCompare(b));

  it('EN and SL should have the same set of keys', () => {
    const enNorm = normalise(enKeys);
    const slNorm = normalise(slKeys);

    enNorm.forEach(key => {
      if (!slNorm.includes(key)) {
        console.error(`Missing key in SL: ${key}`);
      }
    });

    slNorm.forEach(key => {
      if (!enNorm.includes(key)) {
        console.error(`Missing key in EN: ${key}`);
      }
    });

    expect(slNorm).toEqual(enNorm);
  });

  it('every static key used in the code exists in both locales', () => {
    const sources = import.meta.glob<string>(['../**/*.{ts,tsx}', '!../**/*.test.{ts,tsx}', '!../api/generated/**'], {
      query: '?raw',
      import: 'default',
      eager: true,
    });
    // t('a.b'), i18n.t('a.b') and <Trans i18nKey="a.b">; keys built at runtime are not covered
    const patterns = [/(?<![\w.])(?:i18n\.)?t\(\s*(['"])([^'"]+)\1/g, /i18nKey=\{?\s*(['"])([^'"]+)\1/g];
    const used = new Set(
      Object.values(sources).flatMap((code) => patterns.flatMap((re) => [...code.matchAll(re)].map((m) => m[2])))
    );
    const missing = (keys: string[]) => {
      const known = new Set(normalise(keys));
      return [...used].filter((key) => !known.has(key.replace(pluralSuffix, '')));
    };

    expect(used.size).toBeGreaterThan(250);
    expect({ en: missing(enKeys), sl: missing(slKeys) }).toEqual({ en: [], sl: [] });
  });

  it('counts the analysed sources in all four Slovenian plural forms', async () => {
    const i18n = i18next.createInstance();
    await i18n.init({ lng: 'sl', resources: { sl: { translation: sl } } });

    expect([1, 2, 3, 5].map((count) => i18n.t('briefingDetail.sourcesCount', { count }))).toEqual([
      '1 analiziran vir',
      '2 analizirana vira',
      '3 analizirani viri',
      '5 analiziranih virov',
    ]);
  });

  it('counts the audit entries in all four Slovenian plural forms', async () => {
    const i18n = i18next.createInstance();
    await i18n.init({ lng: 'sl', resources: { sl: { translation: sl } } });

    expect([1, 2, 3, 5].map((count) => i18n.t('audit.entries', { count, formatted: String(count) }))).toEqual([
      '1 zapis',
      '2 zapisa',
      '3 zapisi',
      '5 zapisov',
    ]);
  });

  it('all keys should return strings, not objects', () => {
    const checkValue = (obj: Record<string, unknown>, path: string) => {
        const parts = path.split('.');
        let current: unknown = obj;
        for (const part of parts) {
            current = (current as Record<string, unknown>)[part];
        }
        if (Array.isArray(current)) {
            // Arrays are explicitly allowed for use cases using returnObjects: true
            expect(Array.isArray(current)).toBe(true);
        } else {
            expect(typeof current).toBe('string');
        }
    };

    enKeys.forEach(key => checkValue(en as Record<string, unknown>, key));
    slKeys.forEach(key => checkValue(sl as Record<string, unknown>, key));
  });

  it('all navigation keys should be present', () => {
    const requiredNavigation = [
      'navigation.dashboard',
      'navigation.briefings',
      'navigation.topics',
      'navigation.sources',
      'navigation.administration',
      'navigation.auditLogs',
      'navigation.systemJobs'
    ];
    requiredNavigation.forEach(key => {
      expect(enKeys).toContain(key);
      expect(slKeys).toContain(key);
    });
  });

  it('all profile and dashboard title/description keys should be present', () => {
    expect(enKeys).toContain('profile.title');
    expect(enKeys).toContain('profile.description');
    expect(enKeys).toContain('dashboard.title');
    expect(enKeys).toContain('dashboard.recentBriefings');
    expect(slKeys).toContain('profile.title');
    expect(slKeys).toContain('profile.description');
    expect(slKeys).toContain('dashboard.title');
    expect(slKeys).toContain('dashboard.recentBriefings');
  });

  // Glossary guard (docs/guides/i18n-glossary.md): the SL UI calls a briefing "dnevni pregled".
  it('SL copy uses the glossary term for a briefing', () => {
    const texts = (value: unknown): string[] => {
      if (typeof value === 'string') return [value];
      return typeof value === 'object' && value !== null ? Object.values(value).flatMap(texts) : [];
    };

    expect(texts(sl)).toContain(sl.system.news[0].items[0].desc);
    expect(texts(sl).filter((text) => /briefing|poročil/i.test(text))).toEqual([]);
  });
});

// The texts of the "About Povzetkar" dialog and the news on the landing page are arrays, which the key check above
// does not look into. They are written by hand in both languages (POV-264). The release dates are checked against
// CHANGELOG.md in scripts/qa/tests/test_news.py: Vite serves no file outside frontend/.
describe('news and roadmap texts', () => {
  interface Entry {
    title: string;
    desc: string;
  }

  const expectTranslated = (enEntries: Entry[], slEntries: Entry[]) => {
    expect(slEntries).toHaveLength(enEntries.length);
    enEntries.forEach((entry, i) => {
      for (const field of ['title', 'desc'] as const) {
        expect(entry[field].trim()).not.toBe('');
        expect(slEntries[i][field].trim()).not.toBe('');
        expect(slEntries[i][field]).not.toBe(entry[field]);
      }
    });
  };

  const releases = (news: typeof en.system.news) => news.map(({ version, date }) => ({ version, date }));

  it('news have the same releases in both languages, and every item is translated', () => {
    expect(en.system.news.length).toBeGreaterThan(0);
    expect(releases(sl.system.news)).toEqual(releases(en.system.news));
    en.system.news.forEach((release, i) => {
      expect(release.items.length).toBeGreaterThan(0);
      expectTranslated(release.items, sl.system.news[i].items);
    });
  });

  it('roadmap phases are translated', () => {
    expect(en.system.roadmap_phases.length).toBeGreaterThan(0);
    expectTranslated(en.system.roadmap_phases, sl.system.roadmap_phases);
  });
});
