import { useEffect, useRef } from 'react';
import { useEventStore, type JobStatusChangedEvent } from '../store/eventStore';
import { toast } from 'sonner';
import i18n from 'i18next';
import logger from '../util/logger'; // Added import for logger

import { useShallow } from 'zustand/react/shallow';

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
    logger.info(`[SSE] Connecting to ${url}...`); // Replaced console.log with logger.info
    setConnectionStatus('connecting');
    
    const es = new EventSource(url, { withCredentials: true });
    eventSourceRef.current = es;

    es.onopen = () => {
      logger.info('[SSE] Connection established'); // Replaced console.log with logger.info
      setLastEvent('CONNECTED');
      setConnectionStatus('connected');
    };

    es.onerror = (e) => {
      logger.error('[SSE] Connection error', { detail: e }); // Replaced console.error with logger.error
      setLastEvent('ERROR');
      setConnectionStatus('disconnected');
    };

    // Listen for specific event types from backend (EventApiResource.java)
    es.addEventListener('JOB_STATUS_CHANGED', (event: MessageEvent) => {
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
      setLastEvent('PULSE');
    });

    return () => {
      logger.info('[SSE] Closing connection'); // Replaced console.log with logger.info
      es.close();
      eventSourceRef.current = null;
      setConnectionStatus('disconnected');
    };
  }, [updateJobStatus, setLastEvent, setConnectionStatus, triggerNotificationSound]);

  return { isConnected: !!eventSourceRef.current };
}
