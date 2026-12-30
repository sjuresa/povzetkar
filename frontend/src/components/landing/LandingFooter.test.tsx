import { render, screen } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import { LandingFooter } from './LandingFooter';

vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string, values?: Record<string, string>) => (values ? `${key} ${Object.values(values).join(' ')}` : key),
    i18n: { language: 'en' },
  }),
}));

vi.mock('../layout/BrandMark', () => ({ BrandMark: () => null }));

describe('LandingFooter', () => {
  it('shows the version with its release date in the format of the language', () => {
    render(<LandingFooter metadata={{ version: '0.22.0', releaseDate: '2026-12-25' }} />);

    expect(screen.getByText('landing.footer.version_info 0.22.0 Dec 25, 2026')).toBeInTheDocument();
  });

  it('shows only the version when it is not released yet', () => {
    render(<LandingFooter metadata={{ version: '0.23.0-SNAPSHOT', releaseDate: null }} />);

    expect(screen.getByText('landing.footer.version_only 0.23.0-SNAPSHOT')).toBeInTheDocument();
  });
});
