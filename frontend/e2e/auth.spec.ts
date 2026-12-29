import { test, expect } from './fixtures/csp';

test.describe('Auth & Authorization', () => {
  test('login button redirects to /auth/login', async ({ page }) => {
    // Force unauthenticated state
    await page.route('**/api/v1/users/me', route => route.fulfill({
      status: 401,
      contentType: 'application/json',
      body: JSON.stringify({ data: null, error: { code: 'UNAUTHORIZED', message: 'Unauthorized' } })
    }));

    // Mock the auth login redirect to avoid backend dependency
    await page.route('**/auth/login', route => route.fulfill({
      status: 200,
      contentType: 'text/html',
      body: '<html lang="en"><body>Mock Login Page</body></html>'
    }));

    await page.goto('/');
    
    // Find the login CTA and click it
    const loginButton = page.getByTestId('hero-cta');
    await expect(loginButton).toBeVisible();
    
    test.setTimeout(60000);
    await loginButton.click();
    
    await page.waitForURL(url => url.toString().includes('/auth/login'), { timeout: 15000 });
    
    const currentUrl = page.url();
    expect(currentUrl).toContain('/auth/login');
  });

  /**
   * TC-SEC-003 / PW-007: Session Expiry Auto-Login
   * Verifies that a 401 response from a protected API triggers an automatic redirect
   * to /auth/login with the current path encoded as a ?redirect= param.
   * The backend LoginResource.resolveSafeDestination() validates and applies the redirect
   * after OAuth completes, returning the user to their original page.
   */
  test('401 from protected API redirects to /auth/login with redirect param (SEC-003)', async ({ page }) => {
    // 1. Mock Auth — authenticated user on first /me call (session appears valid initially)
    let meCallCount = 0;
    await page.route('**/api/v1/users/me', route => {
      meCallCount++;
      if (meCallCount === 1) {
        return route.fulfill({
          status: 200,
          contentType: 'application/json',
          body: JSON.stringify({
            data: { id: 1, name: 'Test User', email: 'user@povzetkar.ai', permissions: ['TOPIC_VIEW'] },
            error: null,
            meta: { timestamp: new Date().toISOString() }
          })
        });
      }
      return route.fulfill({
        status: 401,
        contentType: 'application/json',
        body: JSON.stringify({ data: null, error: { code: 'UNAUTHORIZED', message: 'Unauthorized' }, meta: { timestamp: new Date().toISOString() } })
      });
    });

    // 2. Mock dashboard — returns 401 to simulate session expiry mid-use
    await page.route('**/api/v1/dashboard', route => route.fulfill({
      status: 401,
      contentType: 'application/json',
      body: JSON.stringify({ data: null, error: { code: 'UNAUTHORIZED', message: 'Unauthorized' }, meta: { timestamp: new Date().toISOString() } })
    }));

    // The event stream stays accepted, so the dashboard's 401 is the only trigger (POV-263)
    await page.route('**/api/v1/events/stream', route => route.fulfill({
      status: 200,
      contentType: 'text/event-stream',
      body: 'event: CONNECTED\ndata: {}\n\n'
    }));

    // 3. Intercept the navigation to /auth/login before it leaves the SPA
    await page.route('**/auth/login**', route => {
      return route.fulfill({
        status: 200,
        contentType: 'text/html',
        body: '<html lang="en"><body>Mock Login</body></html>'
      });
    });

    // 4. Navigate to dashboard (authenticated route)
    await page.goto('/dashboard');

    // 5. Wait for the redirect to /auth/login to fire
    await page.waitForURL(url => url.toString().includes('/auth/login'), { timeout: 10000 });

    // 6. Assert: URL contains redirect param pointing to /dashboard
    const currentUrl = page.url();
    expect(currentUrl).toContain('/auth/login');
    expect(currentUrl).toContain('redirect=');
    const url = new URL(currentUrl);
    const redirectParam = url.searchParams.get('redirect');
    expect(redirectParam).toBe('/dashboard');
  });

  /**
   * TC-GRX-007: Expired Session on the Event Stream (POV-263)
   * The real EventSource gets a 401: the browser closes it without a retry, the app checks the session and goes
   * to the sign-in. /me answers 401 only once the stream was requested, so nothing else can cause the redirect.
   */
  test('401 on the event stream redirects to /auth/login with redirect param', async ({ page }) => {
    const json = (status: number, data: unknown) => ({
      status,
      contentType: 'application/json',
      body: JSON.stringify({ data, error: null, meta: { timestamp: new Date().toISOString() } })
    });
    let streamAccept: string | undefined;

    await page.route('**/api/v1/users/me', route => route.fulfill(streamAccept === undefined
      ? json(200, { id: 1, name: 'Test User', email: 'user@povzetkar.ai', permissions: ['TOPIC_VIEW'] })
      : json(401, null)));
    await page.route('**/api/v1/dashboard', route => route.fulfill(json(200, {})));
    await page.route('**/api/v1/system/metadata', route => route.fulfill(json(200, {})));
    await page.route('**/api/v1/events/stream', route => {
      streamAccept = route.request().headers()['accept'];
      return route.fulfill({ status: 401 });
    });
    await page.route('**/auth/login**', route => route.fulfill({
      status: 200,
      contentType: 'text/html',
      body: '<html lang="en"><body>Mock Login</body></html>'
    }));

    await page.goto('/dashboard');
    await page.waitForURL(url => url.pathname === '/auth/login', { timeout: 10000 });

    expect(streamAccept).toBe('text/event-stream');
    expect(new URL(page.url()).searchParams.get('redirect')).toBe('/dashboard');
  });

  /**
   * TC-SEC-004 / PW-008: Landing Page 401 Regression
   * Verifies that an unauthenticated user whose /me call returns 401 stays on the
   * landing page and is NOT redirected to /auth/login. The interceptor must only
   * auto-redirect when the user was previously authenticated (session expiry case).
   */
  test('unauthenticated /me 401 does not trigger auto-login redirect (SEC-004)', async ({ page }) => {
    // 1. Mock /me as 401 — unauthenticated user hitting the app for the first time
    await page.route('**/api/v1/users/me', route => route.fulfill({
      status: 401,
      contentType: 'application/json',
      body: JSON.stringify({ data: null, error: { code: 'UNAUTHORIZED', message: 'Unauthorized' }, meta: { timestamp: new Date().toISOString() } })
    }));

    // 2. Mock system metadata (public endpoint used by LandingPage)
    await page.route('**/api/v1/system/metadata', route => route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({ data: {}, error: null, meta: { timestamp: new Date().toISOString() } })
    }));

    // 3. Navigate to root
    await page.goto('/');

    // 4. Assert: user stays on landing page, no redirect to /auth/login
    await expect(page.getByTestId('hero-cta')).toBeVisible();
    expect(page.url()).not.toContain('/auth/login');
    expect(page.url()).toMatch(/localhost:\d+\/?$/);
  });

  /**
   * TC-SEC-002 / PW-006: Role Protection
   * Verifies that admin sections are blocked for users without admin permissions.
   * The adminLayoutRoute.beforeLoad guard in router.tsx checks for ADMIN_AUDIT_LOG_VIEW
   * or ADMIN_DASHBOARD_VIEW permissions and redirects to /dashboard if missing.
   */
  test('non-admin user is redirected away from admin routes (SEC-002)', async ({ page }) => {
    // 1. Mock Auth — authenticated user with NO admin permissions
    await page.route('**/api/v1/users/me', route => route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        data: {
          id: 1,
          name: 'Regular User',
          email: 'user@povzetkar.ai',
          permissions: []
        },
        error: null,
        meta: { timestamp: new Date().toISOString() }
      })
    }));

    // 2. Mock Dashboard API — prevent error boundary after redirect
    await page.route('**/api/v1/dashboard', route => route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        data: { briefings: [], topics: [] },
        error: null,
        meta: { timestamp: new Date().toISOString() }
      })
    }));

    // 3. Attempt to navigate to admin-protected route
    await page.goto('/admin/audit-log');

    // 4. Assert: redirected to /dashboard (adminLayoutRoute.beforeLoad guard)
    await expect(page).toHaveURL('/dashboard');
  });
});
