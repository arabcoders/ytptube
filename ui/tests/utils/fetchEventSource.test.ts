import { afterEach, beforeEach, describe, expect, it, mock, spyOn } from 'bun:test';
import { fetchEventSource } from '~/utils/fetchEventSource';
import type { FetchEventSourceInit } from '~/types/events';

let page: EventTarget & { hidden: boolean };
let controller: AbortController;
let options: FetchEventSourceInit;
const originalConfig = Object.getOwnPropertyDescriptor(globalThis, 'useRuntimeConfig');
const originalDocument = Object.getOwnPropertyDescriptor(globalThis, 'document');

beforeEach(() => {
  Object.defineProperty(globalThis, 'useRuntimeConfig', {
    configurable: true,
    writable: true,
    value: () => ({ app: { baseURL: '/base-path' } }),
  });
  page = Object.assign(new EventTarget(), { hidden: false });
  Object.defineProperty(globalThis, 'document', { configurable: true, value: page });
  controller = new AbortController();
  options = {
    headers: { Accept: 'text/event-stream' },
    onopen: async () => {},
    signal: controller.signal,
    onmessage: mock(() => {}),
    onclose: mock(() => {}),
    onerror(error) {
      throw error;
    },
  };
});

afterEach(() => {
  controller.abort();
  mock.restore();
  if (originalConfig) {
    Object.defineProperty(globalThis, 'useRuntimeConfig', originalConfig);
  } else {
    Reflect.deleteProperty(globalThis, 'useRuntimeConfig');
  }
  if (originalDocument) {
    Object.defineProperty(globalThis, 'document', originalDocument);
  } else {
    Reflect.deleteProperty(globalThis, 'document');
  }
});

function stream(text: string): Response {
  const body = new ReadableStream<Uint8Array>({
    start(source) {
      for (const byte of new TextEncoder().encode(text)) {
        source.enqueue(Uint8Array.of(byte));
      }
      source.close();
    },
  });
  return new Response(body, { headers: { 'Content-Type': 'text/event-stream; charset=UTF-8' } });
}

describe('fetchEventSource', () => {
  it('split log lines', async () => {
    spyOn(globalThis, 'fetch').mockResolvedValue(
      stream(': ping\n\nevent: data\r\ndata: café\r\ndata: 二\r\n\r\ndata: incomplete'),
    );
    await fetchEventSource('/logs', options);
    expect(options.onmessage).toHaveBeenCalledTimes(1);
    expect(options.onmessage).toHaveBeenCalledWith({ id: '', event: 'data', data: 'café\n二' });
    expect(options.onclose).toHaveBeenCalledTimes(1);
  });

  it('background console', async () => {
    page.hidden = true;
    options.openWhenHidden = true;
    options.headers['Last-Event-ID'] = '4';
    const request = spyOn(globalThis, 'fetch').mockResolvedValue(
      stream('id: 5\nevent: output\ndata: ok\n\nid: 6\nevent: close\ndata: {}\n\n'),
    );
    await fetchEventSource('/api/system/terminal/session/stream?since=4', options);
    const [url, init] = request.mock.calls[0]!;
    expect(url).toBe('/base-path/api/system/terminal/session/stream?since=4');
    expect(init?.credentials).toBe('same-origin');
    expect(new Headers(init?.headers).get('Last-Event-ID')).toBe('4');
    expect(options.onmessage).toHaveBeenCalledWith({ id: '5', event: 'output', data: 'ok' });
    expect(options.onmessage).toHaveBeenCalledWith({ id: '6', event: 'close', data: '{}' });
  });

  it('expired session', async () => {
    const request = spyOn(globalThis, 'fetch').mockResolvedValue(
      new Response(null, { status: 403 }),
    );
    options.onopen = async (response) => {
      throw new Error(String(response.status));
    };
    await expect(fetchEventSource('/console', options)).rejects.toThrow('403');
    expect(request).toHaveBeenCalledTimes(1);
  });

  it('cancel retry', async () => {
    const request = spyOn(globalThis, 'fetch').mockRejectedValue(new Error('Offline'));
    options.onerror = () => {
      queueMicrotask(() => controller.abort());
    };
    await fetchEventSource('/logs', options);
    expect(request).toHaveBeenCalledTimes(1);
    expect(options.onclose).not.toHaveBeenCalled();
  });

  it('hidden logs', async () => {
    page.hidden = true;
    const request = spyOn(globalThis, 'fetch').mockResolvedValue(
      stream('event: log_lines\ndata: current\n\n'),
    );
    const run = fetchEventSource('/logs', options);
    expect(request).not.toHaveBeenCalled();
    page.hidden = false;
    page.dispatchEvent(new Event('visibilitychange'));
    await run;
    expect(options.onmessage).toHaveBeenCalledWith({ id: '', event: 'log_lines', data: 'current' });
  });
});
