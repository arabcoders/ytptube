import { expect, it } from 'bun:test';
import type { Preset } from '~/types/presets';
import { decode } from '~/utils';
import {
  exportPreset,
  isPresetWorkerLimit,
  movePresetAction,
  normalizePresetActions,
  parsePresetActions,
} from '~/utils/presets';

const preset: Preset = {
  id: 7,
  name: 'example',
  description: '',
  folder: '',
  template: '',
  cookies: 'private',
  cli: '',
  default: false,
  priority: 0,
  max_workers: 0,
  actions: {},
};

it.each([0, 1, 1000])('exports valid limit %i', (max_workers) => {
  const exported = exportPreset({ ...preset, max_workers });

  if (typeof exported !== 'string') throw new Error('Preset export failed');
  const item = decode(exported);
  expect(item).toEqual({ _type: 'preset', _version: '2.6', name: 'example', max_workers });
  expect(isPresetWorkerLimit(max_workers)).toBe(true);
});

it.each([-1, 1.5, 1001, '2', null])('rejects invalid limit %s', (value) => {
  expect(isPresetWorkerLimit(value)).toBe(false);
});

it('exports stable action keys', () => {
  const exported = exportPreset(
    {
      ...preset,
      actions: {
        after_download: [
          { tool: 17, options: { LANGUAGE: 'es' } },
          { tool: 8, options: {} },
          { tool: 17, options: { LANGUAGE: 'en' } },
        ],
      },
    },
    [
      { id: 8, key: 'tool.extract.flac' },
      { id: 17, key: 'tool.whisper.subtitles' },
    ],
  );

  if (typeof exported !== 'string') throw new Error('Preset export failed');
  expect(decode(exported)).toEqual({
    _type: 'preset',
    _version: '2.8',
    name: 'example',
    max_workers: 0,
    actions: {
      after_download: [
        { tool: 'tool.whisper.subtitles', options: { LANGUAGE: 'es' } },
        { tool: 'tool.extract.flac' },
        { tool: 'tool.whisper.subtitles', options: { LANGUAGE: 'en' } },
      ],
    },
  });
});

it('rejects missing export tools', () => {
  const item: Preset = { ...preset, actions: { after_download: [{ tool: 17 }] } };
  expect(exportPreset(item, [])).toEqual({ missing: 17 });
  expect(
    exportPreset(item, [
      { id: 16, key: 'tool.extract.flac' },
      { id: 18, key: 'tool.whisper.subtitles' },
    ]),
  ).toEqual({ missing: 17 });
});

it('resolves stable action keys', () => {
  expect(
    parsePresetActions(
      {
        after_download: [
          { tool: 'tool.extract.flac', options: { MODE: 'copy' } },
          { tool: 'tool.whisper.subtitles' },
        ],
      },
      '2.8',
      [
        { id: 8, key: 'tool.extract.flac' },
        { id: 17, key: 'tool.whisper.subtitles' },
      ],
    ),
  ).toEqual([
    { ref: 'tool.extract.flac', tool: 8, options: { MODE: 'copy' } },
    { ref: 'tool.whisper.subtitles', tool: 17 },
  ]);
});

it('keeps old references unresolved', () => {
  expect(
    parsePresetActions(
      { after_download: [{ tool: 'tool.extract.flac', options: { MODE: 'copy' } }] },
      '2.7',
      [{ id: 8, key: 'tool.extract.flac' }],
    ),
  ).toEqual([{ ref: 'tool.extract.flac', options: { MODE: 'copy' } }]);
});

it('keeps missing references ordered', () => {
  expect(
    parsePresetActions(
      {
        after_download: [
          { tool: 'tool.missing', options: { MODE: 'copy' } },
          { tool: 'tool.extract.flac' },
        ],
      },
      '2.8',
      [{ id: 8, key: 'tool.extract.flac' }],
    ),
  ).toEqual([
    { ref: 'tool.missing', options: { MODE: 'copy' } },
    { ref: 'tool.extract.flac', tool: 8 },
  ]);
});

it('rejects malformed actions', () => {
  expect(parsePresetActions(undefined, '2.8', [])).toBeNull();
  expect(parsePresetActions({ after_download: 'bad' }, '2.8', [])).toBeNull();
  expect(parsePresetActions({ after_download: [{ tool: 8 }] }, '2.8', [])).toBeNull();
  expect(
    parsePresetActions(
      { after_download: [{ tool: 'tool.extract.flac', options: { BAD: {} } }] },
      '2.8',
      [],
    ),
  ).toBeNull();
  expect(parsePresetActions({}, '2.8', [])).toEqual([]);
});

it('keeps action order', () => {
  const actions = [
    { tool: 3, options: { mode: 'copy' } },
    { tool: 1 },
    { tool: 3, options: { enabled: false, count: 0 } },
  ];

  expect(normalizePresetActions({ after_download: actions })).toEqual({
    after_download: actions,
  });
  expect(normalizePresetActions({ after_download: [] })).toEqual({});
  expect(normalizePresetActions(undefined)).toEqual({});
});

it('moves actions by index', () => {
  expect(movePresetAction(['a', 'b', 'c'], 0, 2)).toEqual(['b', 'c', 'a']);
  expect(movePresetAction(['a', 'b', 'c'], 2, 0)).toEqual(['c', 'a', 'b']);
  expect(movePresetAction(['a', 'b', 'c'], 1, 1)).toEqual(['a', 'b', 'c']);
  expect(movePresetAction(['a', 'b', 'c'], 0, 3)).toEqual(['a', 'b', 'c']);
});
