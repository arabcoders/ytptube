import { afterEach, beforeEach, describe, expect, it, mock, spyOn } from 'bun:test';

import { useRetries } from '~/composables/useRetries';
import type { RetryRule } from '~/types/retries';
import * as utils from '~/utils';
import {
  attemptOptions,
  defaultLabels,
  exportRetry,
  importRetry,
  retryDuration,
  retryInput,
} from '~/utils/retries';

const rule: RetryRule = {
  id: 2,
  name: '再試行',
  description: '',
  extractor: 'youtube',
  pattern: 'HTTP Error 403',
  regex: false,
  attempts: 0,
  delays: [0, 305, 900],
  fresh: false,
  priority: 8,
  enabled: false,
  conditions: [{ id: 12, name: 'First retry' }],
};

const originalState = globalThis.useState;
const originalNavigate = globalThis.navigateTo;
const navigate = mock(() => {});

beforeEach(() => {
  const pending = { value: null };
  Object.assign(globalThis, { useState: () => pending, navigateTo: navigate });
  navigate.mockClear();
});

afterEach(() => {
  mock.restore();
  if (originalState) globalThis.useState = originalState;
  else Reflect.deleteProperty(globalThis, 'useState');
  if (originalNavigate) globalThis.navigateTo = originalNavigate;
  else Reflect.deleteProperty(globalThis, 'navigateTo');
});

describe('useRetries', () => {
  it('loads every page', async () => {
    const next = { ...rule, id: 3, name: 'Timeout', enabled: true };
    const request = spyOn(utils, 'request')
      .mockResolvedValueOnce(
        Response.json({ items: [rule], pagination: { page: 1, has_next: true } }),
      )
      .mockResolvedValueOnce(
        Response.json({ items: [next], pagination: { page: 2, has_next: false } }),
      );

    expect(await useRetries().all()).toEqual([rule, next]);
    expect(request.mock.calls).toEqual([['/api/retries/?page=1'], ['/api/retries/?page=2']]);
  });

  it('rejects partial lists', async () => {
    spyOn(utils, 'request')
      .mockResolvedValueOnce(
        Response.json({ items: [rule], pagination: { page: 1, has_next: true } }),
      )
      .mockResolvedValueOnce(Response.json({ error: 'Failed' }, { status: 500 }));
    await expect(useRetries().all()).rejects.toMatchObject({ status: 500 });
  });

  it('transfers draft once', () => {
    const request = spyOn(utils, 'request');
    const error = 'example.com?private=remove\nHTTP Error 403';
    useRetries().createRule({ extractor: 'youtube', error });
    expect(navigate.mock.calls).toEqual([['/retries']]);
    expect(useRetries().takeDraft()).toEqual({ extractor: 'youtube', pattern: error });
    expect(useRetries().takeDraft()).toBeNull();
    expect(request).not.toHaveBeenCalled();
  });

  it('isolates pattern tests', async () => {
    const request = spyOn(utils, 'request').mockResolvedValue(Response.json({ status: false }));
    const sample = { error: 'Timeout', extractor: 'example' };
    expect(await useRetries().testPattern(sample, rule)).toEqual({ status: false });
    expect(JSON.parse(String(request.mock.calls[0]?.[1]?.body))).toEqual({
      ...sample,
      match: { extractor: rule.extractor, regex: rule.regex, pattern: rule.pattern },
    });
  });

  it('offers exhausted attempts', () => {
    const t = (key: string) => key;
    expect(attemptOptions(0, 1, '', t).map((item) => item.value)).toEqual([1]);
    const items = attemptOptions(3, 1, '', t);
    expect(items.map((item) => item.value)).toEqual([1, 2, 3, 4]);
    expect(items.at(-1)?.label).toContain('retries.status.exhausted');
    const large = attemptOptions(1000000, 201, '345', t);
    expect(large.slice(-4).map((item) => item.value)).toEqual([201, 345, 1000000, 1000001]);
  });

  it('previews edited rule', async () => {
    const request = spyOn(utils, 'request').mockResolvedValueOnce(
      Response.json({
        status: 'eligible',
        rule: { id: 2, name: rule.name },
        condition: rule.conditions[0],
      }),
    );
    const draft = { ...retryInput(rule), id: rule.id, enabled: true, attempts: null };
    const sample = { extractor: rule.extractor, error: rule.pattern, attempt: 1, rule: draft };
    const preview = await useRetries().test(sample);

    expect(request.mock.calls).toEqual([
      ['/api/retries/test', { method: 'POST', body: JSON.stringify(sample) }],
    ]);
    expect(preview.condition).toEqual(rule.conditions[0]!);
  });

  it('writes editable fields', async () => {
    const request = spyOn(utils, 'request').mockImplementation(async () => Response.json(rule));
    const retries = useRetries();
    await retries.replace(rule.id, rule);
    await retries.patch(rule.id, { attempts: null, fresh: false });

    expect(request.mock.calls[0]?.[0]).toBe('/api/retries/2');
    expect(JSON.parse(String(request.mock.calls[0]?.[1]?.body))).toEqual(retryInput(rule));
    expect(request.mock.calls[1]).toEqual([
      '/api/retries/2',
      { method: 'PATCH', body: JSON.stringify({ attempts: null, fresh: false }) },
    ]);
  });

  it('preserves portable overrides', () => {
    const imported = importRetry(exportRetry(rule));
    expect(imported).toEqual(retryInput(rule));
    expect(imported).toMatchObject({
      attempts: 0,
      delays: [0, 305, 900],
      enabled: false,
      fresh: false,
    });
    expect(imported).not.toHaveProperty('id');
    expect(imported).not.toHaveProperty('conditions');
    expect(retryInput()).toMatchObject({ attempts: null, fresh: null, delays: [] });
    const copy = retryInput(rule);
    copy.delays.reverse();
    expect(rule.delays).toEqual([0, 305, 900]);
  });

  it('rejects malformed imports', () => {
    expect(importRetry('invalid')).toBeNull();
    expect(importRetry(utils.encode({ ...rule, _type: 'condition', _version: '1.0' }))).toBeNull();
    expect(
      importRetry(utils.encode({ ...rule, _type: 'retry', _version: '1.0', delays: [-1] })),
    ).toBeNull();
  });

  it('shows inherited settings', () => {
    const labels: Record<string, string> = {
      'common.defaultSource': 'Default',
      'common.immediate': 'Immediate',
      'common.yesLabel': 'Yes',
      'common.noLabel': 'No',
    };
    const t = (key: string) => labels[key] ?? key;
    const values = { attempts: 0, delay: 0, fresh: false };
    expect(defaultLabels(undefined, t).fresh).toBe('Default');
    expect(defaultLabels(values, t)).toEqual({
      attempts: 'Default (0)',
      delay: 'Default (Immediate)',
      fresh: 'Default (No)',
    });
    expect(defaultLabels({ ...values, fresh: true }, t).fresh).toBe('Default (Yes)');
  });

  it('keeps exact delays', () => {
    const labels: Record<string, string> = {
      'common.immediate': 'Immediate',
      'common.hourAbbr': 'h',
      'common.minAbbr': 'm',
      'common.secAbbr': 's',
    };
    const t = (key: string) => labels[key] ?? key;
    expect(retryDuration(0, t)).toBe('Immediate');
    expect(retryDuration(3661, t)).toBe('1h 1m 1s');
    expect(retryDuration(305, t)).toBe('5m 5s');
  });
});
