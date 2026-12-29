import { describe, it, expect, vi, beforeAll, beforeEach, afterEach } from 'vitest';
import { renderHook } from '@testing-library/react';
import { useJobEvents, RECONNECT_BASE_MS, RECONNECT_MAX_MS, SESSION_CHECK_TIMEOUT_MS } from './useJobEvents';
import { getApiV1UsersMe } from '../api/generated/users/users';
import { useEventStore } from '../store/eventStore';
import { toast } from 'sonner';
import i18n from 'i18next';
import en from '../../public/locales/en.json';
import sl from '../../public/locales/sl.json';

// Mock dependencies
vi.mock('../store/eventStore', () => ({
  useEventStore: vi.fn(),
}));

vi.mock('sonner', () => ({
  toast: {
    info: vi.fn(),
    success: vi.fn(),
    error: vi.fn(),
  },
}));

vi.mock('../api/generated/users/users', () => ({
  getApiV1UsersMe: vi.fn(),
}));

// Better EventSource Mock
class MockEventSource {
  static readonly CONNECTING = 0;
  static readonly OPEN = 1;
  static readonly CLOSED = 2;
  readyState = MockEventSource.CONNECTING;
  onopen: (() => void) | null = null;
  onerror: ((e: unknown) => void) | null = null;
  listeners: Record<string, ((e: { data: string }) => void)[]> = {};

  constructor() {
    mockEventSourceInstance = this;
    streams.push(this);
  }

  /** The server accepted the stream. */
  open() {
    this.readyState = MockEventSource.OPEN;
    this.onopen?.();
  }

  /** The server answered with something else than a stream: the browser closes it for good. */
  refuse() {
    this.readyState = MockEventSource.CLOSED;
    this.onerror?.(new Event('error'));
  }

  /** The connection dropped: the browser retries by itself. */
  drop() {
    this.readyState = MockEventSource.CONNECTING;
    this.onerror?.(new Event('error'));
  }

  addEventListener(type: string, listener: (e: { data: string }) => void) {
    if (!this.listeners[type]) this.listeners[type] = [];
    this.listeners[type].push(listener);
  }

  emit(type: string, data: unknown) {
    this.listeners[type]?.forEach((l) => l({ data: JSON.stringify(data) }));
  }

  close = vi.fn();
}

let mockEventSourceInstance: MockEventSource | null = null;
const streams: MockEventSource[] = [];

globalThis.EventSource = MockEventSource as unknown as typeof EventSource;

describe('useJobEvents', () => {
  beforeAll(async () => {
    await i18n.init({ lng: 'en', resources: { en: { translation: en }, sl: { translation: sl } } });
  });

  const updateJobStatus = vi.fn();
  const setLastEvent = vi.fn();
  const setConnectionStatus = vi.fn();

  beforeEach(() => {
    mockEventSourceInstance = null;
    streams.length = 0;
    vi.mocked(useEventStore).mockReturnValue({ 
      updateJobStatus, 
      setLastEvent, 
      setConnectionStatus,
      lastEvent: null 
    } as any);
  });

  it('should connect to SSE and handle JOB_STATUS_CHANGED event', () => {
    const { result } = renderHook(() => useJobEvents());

    expect(mockEventSourceInstance).not.toBeNull();
    expect(setConnectionStatus).toHaveBeenCalledWith('connecting');
    
    // Simulate connection open
    mockEventSourceInstance!.onopen!();
    expect(setConnectionStatus).toHaveBeenCalledWith('connected');
    expect(setLastEvent).toHaveBeenCalledWith('CONNECTED');

    // Simulate JOB_STATUS_CHANGED event - wrapped in SSE DTO
    const jobData = { jobId: '123', status: 'RUNNING', jobType: 'GENERATE_TOPIC_BRIEFING' };
    const eventPayload = { type: 'JOB_STATUS_CHANGED', data: jobData };
    mockEventSourceInstance!.emit('JOB_STATUS_CHANGED', eventPayload);

    expect(updateJobStatus).toHaveBeenCalledWith(jobData);
    expect(toast.info).toHaveBeenCalledWith('Job Started: Topic Briefing', expect.objectContaining({
      description: expect.stringContaining('Processing information'),
    }));
    
    expect(result.current).not.toBeNull();
  });

  it('should handle PULSE event', () => {
    renderHook(() => useJobEvents());
    
    // Pulse is also wrapped
    mockEventSourceInstance!.emit('PULSE', { type: 'PULSE', data: {} });
    expect(setLastEvent).toHaveBeenCalledWith('PULSE');
  });

  it('should close connection on unmount', () => {
    const { unmount } = renderHook(() => useJobEvents());
    const closeSpy = mockEventSourceInstance!.close;
    unmount();
    expect(closeSpy).toHaveBeenCalled();
    expect(setConnectionStatus).toHaveBeenCalledWith('disconnected');
  });

  it('writes toasts in the language chosen after the stream opened, without reconnecting', async () => {
    const { rerender } = renderHook(() => useJobEvents());
    const stream = mockEventSourceInstance;

    await i18n.changeLanguage('sl');
    rerender(); // as the app does on a language change: an effect depending on anything language-bound would rerun
    stream!.emit('JOB_STATUS_CHANGED', { data: { jobId: '1', status: 'RUNNING', jobType: 'GENERATE_TOPIC_BRIEFING' } });
    await i18n.changeLanguage('en');

    expect(toast.info).toHaveBeenCalledWith('Opravilo se je začelo: Dnevni pregled teme', {
      description: 'Obdelava podatkov ...',
    });
    expect(mockEventSourceInstance).toBe(stream);
    expect(stream!.close).not.toHaveBeenCalled();
  });

  it('should NOT reconnect when unrelated store state changes', () => {
    const { rerender } = renderHook(() => useJobEvents());
    const initialInstance = mockEventSourceInstance;
    
    // Simulate unrelated store update
    rerender();
    
    expect(mockEventSourceInstance).toBe(initialInstance);
  });

  describe('when the browser has closed the stream for good (POV-263)', () => {
    let visibility: DocumentVisibilityState = 'visible';

    const setVisibility = (state: DocumentVisibilityState) => {
      visibility = state;
      document.dispatchEvent(new Event('visibilitychange'));
    };
    /** Lets the session check settle without moving the clock. */
    const settle = () => vi.advanceTimersByTimeAsync(0);
    const latest = () => streams[streams.length - 1];

    beforeEach(() => {
      vi.useFakeTimers();
      visibility = 'visible';
      Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => visibility });
      vi.mocked(getApiV1UsersMe).mockReset().mockResolvedValue({ data: { id: 1, roles: [{ name: 'user' }] } } as never);
    });

    afterEach(() => {
      vi.useRealTimers();
      Reflect.deleteProperty(document, 'visibilityState');
    });

    it('reopens the stream when the session is valid, and events still reach the store', async () => {
      renderHook(() => useJobEvents());
      latest().refuse();
      await settle();

      expect(getApiV1UsersMe).toHaveBeenCalledTimes(1);
      expect(setConnectionStatus).toHaveBeenLastCalledWith('disconnected');
      await vi.advanceTimersByTimeAsync(RECONNECT_BASE_MS - 1);
      expect(streams).toHaveLength(1);
      await vi.advanceTimersByTimeAsync(1);
      expect(streams).toHaveLength(2);
      expect(setConnectionStatus).toHaveBeenLastCalledWith('connecting');

      latest().open();
      const job = { jobId: '9', status: 'RUNNING', jobType: 'GENERATE_TOPIC_BRIEFING' };
      latest().emit('JOB_STATUS_CHANGED', { data: job });
      expect(updateJobStatus).toHaveBeenCalledWith(job);
    });

    it('reopens the stream when the session check fails for another reason than a 401', async () => {
      vi.mocked(getApiV1UsersMe).mockRejectedValue({ response: { status: 502 } });
      renderHook(() => useJobEvents());
      latest().refuse();
      await settle();
      await vi.advanceTimersByTimeAsync(RECONNECT_BASE_MS);

      expect(streams).toHaveLength(2);
    });

    it.each([
      ['signed in: the interceptor navigates and the call never settles', () => new Promise(() => {})],
      ['signed out: the 401 is thrown', () => Promise.reject(Object.assign(new Error('Unauthorized'), { response: { status: 401 } }))],
    ])('makes no further attempt after a 401 (%s)', async (_, answer) => {
      vi.mocked(getApiV1UsersMe).mockImplementation(answer as never);
      renderHook(() => useJobEvents());
      latest().refuse();
      await settle();
      await vi.advanceTimersByTimeAsync(RECONNECT_MAX_MS * 3);

      expect(getApiV1UsersMe).toHaveBeenCalledTimes(1);
      expect(streams).toHaveLength(1);
    });

    it.each([
      ['waiting for approval', ['demo']],
      ['rejected or disabled', []],
      ['an administrator without the role user', ['admin']],
    ])('makes no further attempt for an account that may not read the stream (%s)', async (_, roles) => {
      vi.mocked(getApiV1UsersMe).mockResolvedValue({ data: { id: 1, roles: roles.map((name) => ({ name })) } } as never);
      renderHook(() => useJobEvents());
      latest().refuse();
      await settle();
      await vi.advanceTimersByTimeAsync(RECONNECT_MAX_MS * 3);

      expect(getApiV1UsersMe).toHaveBeenCalledTimes(1);
      expect(streams).toHaveLength(1);
      expect(vi.getTimerCount()).toBe(0);
    });

    it('gives up a session check without an answer and reopens the stream', async () => {
      vi.mocked(getApiV1UsersMe).mockImplementation(((options: RequestInit) => new Promise((_, reject) => {
        options.signal!.addEventListener('abort', () => reject(new Error('canceled')));
      })) as never);
      renderHook(() => useJobEvents());
      latest().refuse();
      await vi.advanceTimersByTimeAsync(SESSION_CHECK_TIMEOUT_MS + RECONNECT_BASE_MS - 1);
      expect(streams).toHaveLength(1);
      await vi.advanceTimersByTimeAsync(1);

      expect(streams).toHaveLength(2);
    });

    it('starts with the shortest delay again when the user returns to the tab', async () => {
      renderHook(() => useJobEvents());
      for (let i = 0; i < 5; i++) {
        latest().refuse();
        await settle();
        await vi.advanceTimersByTimeAsync(RECONNECT_MAX_MS);
      }
      setVisibility('hidden');
      latest().refuse();
      const before = streams.length;
      setVisibility('visible');
      await settle();
      await vi.advanceTimersByTimeAsync(RECONNECT_BASE_MS);

      expect(streams).toHaveLength(before + 1);
    });

    it('checks once under Strict Mode, where the first stream is discarded', async () => {
      renderHook(() => useJobEvents(), { reactStrictMode: true });
      expect(streams).toHaveLength(2);
      const [discarded, current] = streams;
      expect(discarded.close).toHaveBeenCalled();

      discarded.refuse();
      current.refuse();
      await settle();
      await vi.advanceTimersByTimeAsync(RECONNECT_BASE_MS);

      expect(getApiV1UsersMe).toHaveBeenCalledTimes(1);
      expect(streams).toHaveLength(3);
    });

    it('doubles the delay up to the cap and resets it after a successful connection', async () => {
      renderHook(() => useJobEvents());

      for (const delay of [3_000, 6_000, 12_000, 24_000, 48_000, 60_000, 60_000]) {
        const before = streams.length;
        latest().refuse();
        await settle();
        await vi.advanceTimersByTimeAsync(delay - 1);
        expect(streams).toHaveLength(before);
        await vi.advanceTimersByTimeAsync(1);
        expect(streams).toHaveLength(before + 1);
      }

      latest().open();
      const before = streams.length;
      latest().refuse();
      await settle();
      await vi.advanceTimersByTimeAsync(RECONNECT_BASE_MS);
      expect(streams).toHaveLength(before + 1);
    });

    it('waits in a hidden tab, then checks once and opens one stream however often the visibility changes', async () => {
      renderHook(() => useJobEvents());
      setVisibility('hidden');
      latest().refuse();
      await vi.advanceTimersByTimeAsync(RECONNECT_MAX_MS * 2);
      expect(getApiV1UsersMe).not.toHaveBeenCalled();

      let finishCheck = () => {};
      vi.mocked(getApiV1UsersMe).mockReturnValue(new Promise((resolve) => {
        finishCheck = () => resolve({ data: { id: 1 } } as never);
      }));
      setVisibility('visible');
      setVisibility('hidden');
      setVisibility('visible'); // during the check
      finishCheck();
      await settle();
      setVisibility('hidden');
      setVisibility('visible'); // during the delay
      await vi.advanceTimersByTimeAsync(RECONNECT_BASE_MS);

      expect(getApiV1UsersMe).toHaveBeenCalledTimes(1);
      expect(streams).toHaveLength(2);
    });

    it('leaves a dropped connection to the browser', async () => {
      renderHook(() => useJobEvents());
      latest().open();
      latest().drop();
      await vi.advanceTimersByTimeAsync(RECONNECT_MAX_MS);

      expect(getApiV1UsersMe).not.toHaveBeenCalled();
      expect(streams).toHaveLength(1);
    });

    it('ignores callbacks of a replaced stream', async () => {
      renderHook(() => useJobEvents());
      const replaced = latest();
      replaced.refuse();
      await settle();
      await vi.advanceTimersByTimeAsync(RECONNECT_BASE_MS);
      latest().open();
      setConnectionStatus.mockClear();

      replaced.refuse();
      replaced.emit('JOB_STATUS_CHANGED', { data: { jobId: '1', status: 'RUNNING', jobType: 'X' } });
      await vi.advanceTimersByTimeAsync(RECONNECT_MAX_MS);

      expect(setConnectionStatus).not.toHaveBeenCalled();
      expect(updateJobStatus).not.toHaveBeenCalled();
      expect(getApiV1UsersMe).toHaveBeenCalledTimes(1);
      expect(streams).toHaveLength(2);
    });

    it('aborts the check on unmount and does nothing afterwards', async () => {
      let finishCheck = () => {};
      vi.mocked(getApiV1UsersMe).mockReturnValue(new Promise((resolve) => {
        finishCheck = () => resolve({ data: { id: 1 } } as never);
      }));
      const { unmount } = renderHook(() => useJobEvents());
      latest().refuse();
      const signal = vi.mocked(getApiV1UsersMe).mock.calls[0][0]?.signal;
      expect(signal?.aborted).toBe(false);

      unmount();
      expect(signal?.aborted).toBe(true);
      finishCheck();
      await settle();
      await vi.advanceTimersByTimeAsync(RECONNECT_MAX_MS);
      expect(streams).toHaveLength(1);
    });

    it('does nothing after an unmount during the delay or in a hidden tab', async () => {
      const first = renderHook(() => useJobEvents());
      latest().refuse();
      await settle();
      first.unmount();
      expect(vi.getTimerCount()).toBe(0);

      const second = renderHook(() => useJobEvents());
      setVisibility('hidden');
      latest().refuse();
      second.unmount();
      setVisibility('visible');
      await vi.advanceTimersByTimeAsync(RECONNECT_MAX_MS);

      expect(getApiV1UsersMe).toHaveBeenCalledTimes(1);
      expect(streams).toHaveLength(2);
    });
  });
});
