export interface NewsItem {
  readonly title: string;
  readonly desc: string;
}

export interface NewsRelease {
  readonly version: string;
  /** ISO date of the release; empty while the version is not published. */
  readonly date: string;
  readonly items: readonly NewsItem[];
}

/** `t('system.news', { returnObjects: true })` answers with the key instead of an array when the text is missing. */
export const asNews = (value: unknown): readonly NewsRelease[] => (Array.isArray(value) ? (value as NewsRelease[]) : []);

/** The newest items across releases; the releases are listed newest first. */
export const latestNews = (releases: readonly NewsRelease[], count: number): readonly NewsItem[] =>
  releases.flatMap((release) => release.items).slice(0, count);
