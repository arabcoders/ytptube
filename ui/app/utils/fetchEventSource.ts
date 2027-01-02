import type { FetchEventSourceInit } from '~/types/events';
import { request } from '~/utils';

async function readEvents(
  body: ReadableStream<Uint8Array>,
  signal: AbortSignal,
  onmessage: FetchEventSourceInit['onmessage'],
): Promise<void> {
  const reader = body.getReader();
  const decoder = new TextDecoder();
  let pending = '';
  let id = '';
  let event = '';
  let data: Array<string> = [];

  try {
    while (!signal.aborted) {
      const { done, value } = await reader.read();
      if (done) {
        return;
      }

      const lines = (pending + decoder.decode(value, { stream: true })).split('\n');
      pending = lines.pop() ?? '';
      for (const raw of lines) {
        signal.throwIfAborted();
        const line = raw.endsWith('\r') ? raw.slice(0, -1) : raw;
        if ('' === line) {
          if (0 < data.length) {
            onmessage({ id, event, data: data.join('\n') });
          }
          id = '';
          event = '';
          data = [];
          continue;
        }

        const colon = line.indexOf(':');
        if (0 >= colon) {
          continue;
        }
        const field = line.slice(0, colon);
        const content = line.slice(colon + 1).replace(/^ /, '');
        if ('data' === field) {
          data.push(content);
        } else if ('event' === field) {
          event = content;
        } else if ('id' === field) {
          id = content;
        }
      }
    }
  } finally {
    reader.releaseLock();
  }
}

export async function fetchEventSource(url: string, options: FetchEventSourceInit): Promise<void> {
  const { signal, headers, openWhenHidden } = options;
  let attempt: AbortController | undefined;
  let resume: (() => void) | undefined;

  const interrupt = (): void => {
    attempt?.abort();
    resume?.();
  };
  if (!openWhenHidden) {
    document.addEventListener('visibilitychange', interrupt);
  }
  signal.addEventListener('abort', interrupt);
  try {
    while (!signal.aborted) {
      if (!openWhenHidden && document.hidden) {
        await new Promise<void>((resolve) => {
          resume = resolve;
        });
        resume = undefined;
        continue;
      }

      attempt = new AbortController();
      const current = attempt.signal;
      try {
        const response = await request(url, { headers: { ...headers }, signal: current });
        current.throwIfAborted();
        await options.onopen(response);
        if (
          !response.ok ||
          !response.body ||
          !response.headers.get('Content-Type')?.startsWith('text/event-stream')
        ) {
          throw new Error(`Expected an event stream (HTTP ${response.status}).`);
        }

        await readEvents(response.body, current, options.onmessage);
        current.throwIfAborted();
        options.onclose?.();
        return;
      } catch (error) {
        if (current.aborted) {
          continue;
        }
        options.onerror(error);
        attempt.abort();
        if (signal.aborted || (!openWhenHidden && document.hidden)) {
          continue;
        }
        await new Promise<void>((resolve) => {
          const timer = setTimeout(resolve, 1000);
          resume = () => {
            clearTimeout(timer);
            resolve();
          };
        });
        resume = undefined;
      } finally {
        attempt.abort();
      }
    }
  } finally {
    document.removeEventListener('visibilitychange', interrupt);
    signal.removeEventListener('abort', interrupt);
  }
}
