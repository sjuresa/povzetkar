import { useEffect, useRef } from 'react';
import { useEventStore, type JobStatusChangedEvent } from '../store/eventStore';
import { toast } from 'sonner';
import i18n from 'i18next';
import logger from '../util/logger'; // Added import for logger

import { useShallow } from 'zustand/react/shallow';
import { getApiV1UsersMe } from '../api/generated/users/users';
import type { UserDTO } from '../api/generated/model';

export const RECONNECT_BASE_MS = 3_000;
export const RECONNECT_MAX_MS = 60_000;
export const SESSION_CHECK_TIMEOUT_MS = 15_000;
/** The role the stream requires (EventApiResource); `admin` does not include it. */
const STREAM_ROLE = 'user';

/**
 * Keeps the job event stream open. The browser retries a dropped connection by itself, but a final answer that is not a
 * stream (an expired session's 401, a 502 during a deploy) closes an EventSource for good and does not say why
 * (POV-263). Then the hook makes one session check, in a visible tab only: on a 401 the API client's interceptor
 * goes to the sign-in; an account without the role `user` may not read the stream, so nothing is retried; after any
 * other result the stream is reopened with a growing delay.
 *
 * Calls the generated client directly rather than `checkAuth`, which logs the UI out on any error.
 */
export function useJobEvents() {
  const { updateJobStatus, setLastEvent, setConnectionStatus, triggerNotificationSound } = useEventStore(
    useShallow((state) => ({
      updateJobStatus: state.updateJobStatus,
      setLastEvent: state.setLastEvent,
      setConnectionStatus: state.setConnectionStatus,
      triggerNotificationSound: state.triggerNotificationSound,
    }))
  );
  const eventSourceRef = useRef<EventSource | null>(null);

  useEffect(() => {
    // Prevent multiple connections in dev (Strict Mode)
    if (eventSourceRef.current) return;

    const url = '/api/v1/events/stream';
    let stopped = false;
    let recovering = false;
    let attempt = 0;
    let timer: ReturnType<typeof setTimeout> | undefined;
    let sessionCheck: AbortController | undefined;

    const checkSessionThenReconnect = async () => {
      const check = new AbortController();
      sessionCheck = check;
      // The API client has no timeout; a check without an answer must not end the recovery
      timer = setTimeout(() => check.abort(), SESSION_CHECK_TIMEOUT_MS);
      try {
        const user = (await getApiV1UsersMe({ signal: check.signal })).data as UserDTO | undefined;
        if (user?.roles && !user.roles.some((role) => role.name === STREAM_ROLE)) return;
      } catch (error) {
        // Signed in, the interceptor is already navigating and this never settles; signed out, nothing to reopen
        if ((error as { response?: { status?: number } }).response?.status === 401) return;
        // Any other failure (server restarting, network) says nothing about the session: try the stream again
      } finally {
        clearTimeout(timer);
      }
      if (stopped) return;
      const delay = Math.min(RECONNECT_BASE_MS * 2 ** attempt, RECONNECT_MAX_MS);
      attempt += 1;
      timer = setTimeout(connect, delay);
    };

    const onVisibilityChange = () => {
      if (document.visibilityState !== 'visible') return;
      document.removeEventListener('visibilitychange', onVisibilityChange);
      attempt = 0; // the user is back: do not keep them waiting for the delay of an earlier outage
      void checkSessionThenReconnect();
    };

    // Single-flight until the next connect()
    const recover = () => {
      if (recovering) return;
      recovering = true;
      if (document.visibilityState === 'visible') void checkSessionThenReconnect();
      else document.addEventListener('visibilitychange', onVisibilityChange);
    };

    function connect() {
      recovering = false;
      logger.info(`[SSE] Connecting to ${url}...`); // Replaced console.log with logger.info
      setConnectionStatus('connecting');

      eventSourceRef.current?.close();
      const es = new EventSource(url, { withCredentials: true });
      eventSourceRef.current = es;
      const isCurrent = () => eventSourceRef.current === es;

      es.onopen = () => {
        if (!isCurrent()) return;
        attempt = 0;
        logger.info('[SSE] Connection established'); // Replaced console.log with logger.info
        setLastEvent('CONNECTED');
        setConnectionStatus('connected');
      };

      es.onerror = (e) => {
        if (!isCurrent()) return;
        logger.error('[SSE] Connection error', { detail: e }); // Replaced console.error with logger.error
        setLastEvent('ERROR');
        setConnectionStatus('disconnected');
        if (es.readyState === EventSource.CLOSED) recover();
      };

      // Listen for specific event types from backend (EventApiResource.java)
      es.addEventListener('JOB_STATUS_CHANGED', (event: MessageEvent) => {
        if (!isCurrent()) return;
        try {
          const payload = JSON.parse(event.data as string) as { data: JobStatusChangedEvent };
          const data = payload.data;
          logger.info('[SSE] Job status changed', { jobData: data }); // Replaced console.log with logger.info

          if (!data?.jobId || !data.jobType) {
            logger.warn('[SSE] Received malformed JOB_STATUS_CHANGED event', { payload });
            return;
          }

          updateJobStatus(data);

          const jobType = data.jobType.toLowerCase();
          // Read at event time, not through the hook: a language change must not reopen the stream
          const job = i18n.t(`admin.jobs.type.${jobType}`, { defaultValue: jobType.replaceAll('_', ' ') });
          const details = data.details ? `: ${data.details}` : '';

          // Show toast for significant changes
          if (data.status === 'RUNNING') {
            toast.info(i18n.t('events.jobStarted', { job }), {
              description: i18n.t('events.jobStartedDesc', { details }),
            });
          } else if (data.status === 'COMPLETED') {
            toast.success(i18n.t('events.jobCompleted', { job }), {
              description: i18n.t('events.jobCompletedDesc', { details }),
              duration: 5000,
            });
            triggerNotificationSound('success');
          } else if (data.status === 'FAILED') {
            toast.error(i18n.t('events.jobFailed', { job }), {
              description: i18n.t('events.jobFailedDesc', { details }),
              duration: 7000,
            });
            triggerNotificationSound('error');
          }
        } catch (err) {
          logger.error('[SSE] Failed to parse JOB_STATUS_CHANGED event', { error: err as Error }); // Replaced console.error with logger.error
        }
      });

      es.addEventListener('ORCHESTRATION_COMPLETED', (event: MessageEvent) => {
        if (!isCurrent()) return;
        try {
          const payload = JSON.parse(event.data as string) as { data: string };
          const message = payload.data || i18n.t('events.orchestrationFinished');
          toast.success(i18n.t('events.orchestrationComplete'), {
            description: message,
            duration: 5000,
          });
          triggerNotificationSound('success');
        } catch (err) {
          logger.error('[SSE] Failed to parse ORCHESTRATION_COMPLETED event', { error: err as Error });
        }
      });

      es.addEventListener('ORCHESTRATION_PREVIEW_COMPLETED', (event: MessageEvent) => {
        if (!isCurrent()) return;
        try {
          const payload = JSON.parse(event.data as string) as { data: string };
          const message = payload.data || i18n.t('events.previewFinished');
          toast.info(i18n.t('events.orchestrationPreview'), {
            description: message,
            duration: 7000,
          });
          triggerNotificationSound('info');
        } catch (err) {
          logger.error('[SSE] Failed to parse ORCHESTRATION_PREVIEW_COMPLETED event', { error: err as Error });
        }
      });

      es.addEventListener('PULSE', () => {
        if (!isCurrent()) return;
        setLastEvent('PULSE');
      });
    }

    connect();

    return () => {
      logger.info('[SSE] Closing connection'); // Replaced console.log with logger.info
      stopped = true;
      sessionCheck?.abort();
      clearTimeout(timer);
      document.removeEventListener('visibilitychange', onVisibilityChange);
      eventSourceRef.current?.close();
      eventSourceRef.current = null;
      setConnectionStatus('disconnected');
    };
  }, [updateJobStatus, setLastEvent, setConnectionStatus, triggerNotificationSound]);

  return { isConnected: !!eventSourceRef.current };
}
