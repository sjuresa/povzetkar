import { Suspense } from 'react';
import { render, screen } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import i18n from 'i18next';
import { initReactI18next } from 'react-i18next';
import { ErrorPage } from './ErrorPage';

vi.unmock('react-i18next');

describe('ErrorPage', () => {
  it('shows its recovery actions without waiting for the translations', async () => {
    // A locale file that never arrives — the page is also the fallback outside any Suspense boundary
    await Promise.race([
      i18n.use({ type: 'backend', init: () => {}, read: () => {} }).use(initReactI18next).init({ lng: 'en' }),
      new Promise((resolve) => setTimeout(resolve, 20)),
    ]);

    render(
      <Suspense fallback="waiting for translations">
        <ErrorPage />
      </Suspense>
    );

    expect(screen.getByText('Try Refreshing')).toBeInTheDocument();
    expect(screen.getByText('Go to Dashboard')).toBeInTheDocument();
  });
});
