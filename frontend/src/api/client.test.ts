import { describe, it, expect, vi } from 'vitest';
import { AxiosError, type InternalAxiosRequestConfig } from 'axios';
import client from './client';
import logger from '../util/logger';
import { useAuthStore } from '../store/authStore';

vi.unmock('./client');

const failWith = (status: number, error: Record<string, unknown>) => (config: InternalAxiosRequestConfig) =>
  Promise.reject(
    new AxiosError('Request failed', 'ERR_BAD_REQUEST', config, undefined, {
      status,
      statusText: '',
      headers: {},
      config,
      data: { data: null, meta: {}, error },
    })
  );

describe('API client', () => {
  it('logs the detail and error code of an API error', async () => {
    const log = vi.spyOn(logger, 'error').mockImplementation(() => {});

    await expect(
      client.get('/x', { adapter: failWith(400, { detail: 'Name is taken', errorCode: 'DUPLICATE_NAME' }) })
    ).rejects.toThrow();

    expect(log).toHaveBeenCalledWith('[API] Error 400: Name is taken', { status: 400, errorCode: 'DUPLICATE_NAME' });
  });

  // Last in the file: the client keeps its "redirect in progress" flag until the page is left
  it('absorbs a second 401 during the redirect to the sign-in and reloads a page restored from memory', async () => {
    vi.spyOn(logger, 'error').mockImplementation(() => {});
    const location = { pathname: '/dashboard', search: '', hash: '', href: '', reload: vi.fn() };
    vi.stubGlobal('location', location);
    useAuthStore.setState({ isAuthenticated: true });
    const thrown = vi.fn();

    client.get('/a', { adapter: failWith(401, {}) }).catch(thrown);
    client.get('/b', { adapter: failWith(401, {}) }).catch(thrown);
    await vi.waitFor(() => expect(location.href).toBe('/auth/login?redirect=%2Fdashboard'));
    await new Promise((resolve) => setTimeout(resolve, 0));
    globalThis.dispatchEvent(Object.assign(new Event('pageshow'), { persisted: false }));
    expect(location.reload).not.toHaveBeenCalled();
    globalThis.dispatchEvent(Object.assign(new Event('pageshow'), { persisted: true }));
    expect(location.reload).toHaveBeenCalledTimes(1);
    vi.unstubAllGlobals();

    expect(useAuthStore.getState().isAuthenticated).toBe(false);
    expect(thrown).not.toHaveBeenCalled();
  });
});
