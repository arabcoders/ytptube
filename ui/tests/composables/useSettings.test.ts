import { afterEach, describe, expect, it, mock, spyOn } from 'bun:test';

import { useSettings, type Settings } from '~/composables/useSettings';
import * as utils from '~/utils';

const current: Settings<'retries'> = {
  values: { attempts: 3, delay: 300, fresh: true },
  sources: { attempts: 'environment', delay: 'database', fresh: 'default' },
};

afterEach(() => {
  mock.restore();
});

describe('useSettings', () => {
  it('patches editable changes', async () => {
    const updated = {
      values: { attempts: 3, delay: 0, fresh: false },
      sources: { ...current.sources, fresh: 'database' },
    };
    const request = spyOn(utils, 'request')
      .mockResolvedValueOnce(Response.json(current))
      .mockResolvedValueOnce(Response.json(updated));
    const settings = useSettings();
    const original = await settings.get('retries');
    const result = await settings.update('retries', original, {
      attempts: 1,
      delay: 0,
      fresh: false,
    });

    expect(request.mock.calls).toEqual([
      ['/api/settings/retries'],
      [
        '/api/settings/retries',
        { method: 'PATCH', body: JSON.stringify({ delay: 0, fresh: false }) },
      ],
    ]);
    expect(original).toEqual(current);
    expect(result).toEqual(updated);
  });

  it('skips unchanged fields', async () => {
    const request = spyOn(utils, 'request');
    const settings = useSettings();
    const result = await settings.update('retries', current, { attempts: 0, delay: 300 });

    expect(result).toBe(current);
    expect(request).not.toHaveBeenCalled();
  });

  it('preserves validation details', async () => {
    spyOn(utils, 'request').mockResolvedValueOnce(
      Response.json(
        { error: 'Invalid settings', detail: [{ loc: ['delay'], msg: 'Invalid delay' }] },
        { status: 400 },
      ),
    );
    await expect(useSettings().update('retries', current, { delay: -1 })).rejects.toMatchObject({
      status: 400,
      fields: { delay: 'Invalid delay' },
    });
    expect(current.values.delay).toBe(300);
  });
});
