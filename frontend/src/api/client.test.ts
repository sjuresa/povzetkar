import { describe, it, expect, vi } from 'vitest';
import { AxiosError, type InternalAxiosRequestConfig } from 'axios';
import client from './client';
import logger from '../util/logger';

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
});
