import { afterEach, describe, expect, it, mock, spyOn } from 'bun:test';
import { useHistoryState } from '~/composables/useHistoryState';
import type { HistoryRetry, StoreItem } from '~/types/store';
import * as utils from '~/utils';

const waiting: HistoryRetry = {
  rule: { id: 1, name: 'Network' },
  status: 'waiting',
  attempt: 2,
  limit: 4,
  delay: 90,
  fresh: false,
  retry_at: '2026-12-01T18:01:00Z',
};
const failure = {
  _id: 'failed',
  status: 'error',
  extractor: 'Example',
  error: 'timeout',
  retry: waiting,
} as StoreItem;

const listing = (items: StoreItem[]) =>
  Response.json({ items, pagination: { page: 2, per_page: 10 } });

describe('useHistoryState', () => {
  const history = useHistoryState();

  afterEach(() => {
    history.reset();
    mock.restore();
  });

  it('retries during cooldown', async () => {
    history.upsert(failure);
    const request = spyOn(utils, 'request')
      .mockResolvedValueOnce(Response.json({ count: 1 }))
      .mockResolvedValueOnce(listing([]));
    await history.retryItem(failure);
    expect(request.mock.calls[0]).toEqual([
      '/api/history/retry',
      { method: 'POST', body: JSON.stringify({ ids: ['failed'] }) },
    ]);
    expect(history.items.value).toEqual([]);
  });

  it('refreshes edited rules', async () => {
    const updated = {
      ...failure,
      retry: { ...waiting, status: 'disabled' as const, retry_at: null },
    };
    const request = spyOn(utils, 'request')
      .mockResolvedValueOnce(listing([failure]))
      .mockResolvedValueOnce(listing([updated]));
    const loading = history.load(2, { perPage: 10 });
    await history.refresh();
    await history.refresh();
    await loading;
    expect(request).toHaveBeenCalledTimes(2);
    expect(history.items.value[0]?.retry).toEqual(updated.retry);

    request.mockResolvedValueOnce(listing([failure]));
    await history.refresh();
    expect(request.mock.calls[2]?.[0]).toBe('/api/history?type=done&page=2&per_page=10&order=DESC');
    expect(history.items.value[0]?.retry).toEqual(waiting);
  });

  it('keeps concurrent changes', async () => {
    const finished = { ...failure, _id: 'new', status: 'finished' as const };
    const request = spyOn(utils, 'request')
      .mockResolvedValueOnce(listing([failure]))
      .mockResolvedValueOnce(listing([failure]))
      .mockResolvedValueOnce(listing([finished]));
    await history.load();
    const pending = history.refresh();
    history.upsert(finished);
    history.drop(failure._id);
    await pending;
    expect(request).toHaveBeenCalledTimes(3);
    expect(history.items.value).toEqual([finished]);
  });
});
