import { afterEach, beforeAll, beforeEach, describe, expect, it, mock } from 'bun:test';

import type { Preset } from '~/types/presets';

let configState = {
  presets: [] as Preset[],
  app: {
    download_path: '/downloads',
  },
};

mock.module('~/composables/useYtpConfig', () => ({
  useYtpConfig: () => configState,
}));

let usePresetOptions: typeof import('~/composables/usePresetOptions').usePresetOptions;
let useI18n: typeof globalThis.useI18n;

beforeAll(async () => {
  ({ usePresetOptions } = await import('~/composables/usePresetOptions'));
});

beforeEach(() => {
  useI18n = globalThis.useI18n;
  globalThis.useI18n = () => ({
    t: (key: string) => key,
    locale: { value: 'en' },
  });
});

afterEach(() => {
  globalThis.useI18n = useI18n;
});

const buildPreset = (name: string, isDefault: boolean): Preset => ({
  name,
  default: isDefault,
  description: '',
  folder: '',
  template: '',
  cookies: '',
  cli: '',
  priority: 0,
  max_workers: 0,
  actions: {},
});

const setConfigStore = (presets: Preset[]) => {
  configState = {
    presets,
    app: {
      download_path: '/downloads',
    },
  };
};

describe('usePresetOptions', () => {
  it('group_custom_first', () => {
    setConfigStore([buildPreset('default_video', true), buildPreset('custom_audio', false)]);

    const { selectItems } = usePresetOptions();

    expect(selectItems.value).toEqual([
      { type: 'label', label: 'common.customPresets' },
      { label: 'custom_audio', value: 'custom_audio' },
      { type: 'label', label: 'common.defaultPresets' },
      { label: 'default_video', value: 'default_video' },
    ]);
  });

  it('group_default_first', () => {
    setConfigStore([buildPreset('default_video', true), buildPreset('custom_audio', false)]);

    const { selectItems } = usePresetOptions(undefined, { order: 'default-first' });

    expect(selectItems.value).toEqual([
      { type: 'label', label: 'common.defaultPresets' },
      { label: 'default_video', value: 'default_video' },
      { type: 'label', label: 'common.customPresets' },
      { label: 'custom_audio', value: 'custom_audio' },
    ]);
  });
});
