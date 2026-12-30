import { describe, it, expect } from 'vitest';
import {
  formatDate,
  formatDateTime,
  formatDay,
  formatNumber,
  formatNumericDate,
  formatShortDateTime,
  formatTime,
  formatTimestamp,
} from './format';

const at = new Date(2026, 11, 4, 15, 5, 9);

describe('format', () => {
  it('orders a date as the app language does', () => {
    expect(formatDate(at, 'en')).toBe('Dec 4, 2026');
    expect(formatDate(at, 'sl')).toBe('4. dec. 2026');
    expect(formatNumericDate(at, 'en')).toBe('12/4/2026');
    expect(formatNumericDate(at, 'sl')).toBe('4. 12. 2026');
  });

  it('writes a day without a time as the app language does', () => {
    expect(formatDay('2026-12-04', 'en')).toBe('Dec 4, 2026');
    expect(formatDay('2026-12-04', 'sl')).toBe('4. dec. 2026');
  });

  it('keeps the 24-hour clock where the date is written with a month name', () => {
    expect(formatShortDateTime(at, 'en')).toBe('Dec 4, 15:05');
    expect(formatShortDateTime(at, 'sl')).toBe('4. dec., 15:05');
    expect(formatDateTime(at, 'en')).toBe('Dec 4, 2026, 15:05');
    expect(formatDateTime(at, 'sl')).toBe('4. dec. 2026, 15:05');
  });

  it('writes timestamps and times as the app language does', () => {
    expect(formatTimestamp(at, 'en')).toBe('12/4/2026, 3:05:09 PM');
    expect(formatTimestamp(at, 'sl')).toBe('4. 12. 2026, 15:05:09');
    expect(formatTime(at, 'en')).toBe('3:05:09 PM');
    expect(formatTime(at, 'sl')).toBe('15:05:09');
  });

  it('separates thousands as the app language does', () => {
    expect(formatNumber(1234567, 'en')).toBe('1,234,567');
    expect(formatNumber(1234567, 'sl')).toBe('1.234.567');
  });

  it('accepts the ISO string the API sends', () => {
    expect(formatDate('2026-12-04T12:00:00', 'en')).toBe('Dec 4, 2026'); // no offset: the viewer's time, in any zone
  });
});
