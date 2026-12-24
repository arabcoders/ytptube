import { afterEach, describe, expect, it, mock, spyOn } from 'bun:test';
import type { StoreItem } from '~/types/store';
import * as utils from '~/utils';

const error = mock(() => {});
mock.module('~/composables/useNotification', () => ({
  useNotification: () => ({ error }),
}));

const { copyDownloadCommand } = await import('~/utils/copyDownloadCommand');
const fields = {
  url: 'https://example.org/watch?v=1&list=2',
  preset: 'audio',
  folder: 'My Music',
  cookies: '',
  template: '%(title)s.%(ext)s',
  cli: '-x',
};
const item = { ...fields, _id: 'one', status: 'finished' } as StoreItem;

describe('copyDownloadCommand', () => {
  afterEach(() => {
    mock.restore();
    error.mockClear();
  });

  it('copies the complete command with server quoting intact', async () => {
    const command = `-x --paths 'home:/downloads/My Music' '${fields.url}'`;
    const request = spyOn(utils, 'request').mockResolvedValue(Response.json({ command }));
    const copy = spyOn(utils, 'copyText').mockImplementation(() => {});

    await copyDownloadCommand(item);

    expect(request).toHaveBeenCalledWith('/api/yt-dlp/command', {
      method: 'POST',
      body: JSON.stringify(fields),
    });
    expect(copy).toHaveBeenCalledWith(`yt-dlp ${command}`);
  });

  it('leaves the clipboard alone on request failure', async () => {
    spyOn(utils, 'request').mockRejectedValue(new Error('offline'));
    const copy = spyOn(utils, 'copyText').mockImplementation(() => {});

    await copyDownloadCommand(item);

    expect(error).toHaveBeenCalledWith('offline');
    expect(copy).not.toHaveBeenCalled();
  });
});
