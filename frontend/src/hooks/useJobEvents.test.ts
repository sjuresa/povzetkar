import { describe, it, expect, vi, beforeAll, beforeEach } from 'vitest';
import { renderHook } from '@testing-library/react';
import { useJobEvents } from './useJobEvents';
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

// Better EventSource Mock
class MockEventSource {
  onopen: (() => void) | null = null;
  onerror: ((e: unknown) => void) | null = null;
  listeners: Record<string, ((e: { data: string }) => void)[]> = {};

  constructor() {
    mockEventSourceInstance = this;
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
});
