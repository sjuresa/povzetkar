/**
 * Dates, times and numbers in the app language (POV-245). The language is passed in, so a component that renders
 * with `i18n.language` follows the language toggle; without it `Intl` would follow the browser instead.
 */
type DateInput = Date | string;

const toDate = (value: DateInput) => (value instanceof Date ? value : new Date(value));

// Spelled-month formats keep the 24-hour clock in both languages
const CLOCK = { hour: '2-digit', minute: '2-digit', hourCycle: 'h23' } as const;

/** Dec 4, 2026 — 4. dec. 2026 */
export const formatDate = (value: DateInput, lang: string) =>
  toDate(value).toLocaleDateString(lang, { year: 'numeric', month: 'short', day: 'numeric' });

/** A day without a time (2026-12-04), read as local: `new Date` would read it as UTC and show the day before in the west. */
export const formatDay = (day: string, lang: string) => formatDate(`${day}T00:00:00`, lang);

/** 12/4/2026 — 4. 12. 2026 */
export const formatNumericDate = (value: DateInput, lang: string) => toDate(value).toLocaleDateString(lang);

/** Dec 4, 15:05 — 4. dec., 15:05 */
export const formatShortDateTime = (value: DateInput, lang: string) =>
  toDate(value).toLocaleString(lang, { month: 'short', day: 'numeric', ...CLOCK });

/** Dec 4, 2026, 15:05 — 4. dec. 2026, 15:05 */
export const formatDateTime = (value: DateInput, lang: string) =>
  toDate(value).toLocaleString(lang, { year: 'numeric', month: 'short', day: 'numeric', ...CLOCK });

/** 12/4/2026, 3:05:09 PM — 4. 12. 2026, 15:05:09 */
export const formatTimestamp = (value: DateInput, lang: string) => toDate(value).toLocaleString(lang);

export const formatTime = (value: DateInput, lang: string) => toDate(value).toLocaleTimeString(lang);

export const formatNumber = (value: number, lang: string) => value.toLocaleString(lang);
