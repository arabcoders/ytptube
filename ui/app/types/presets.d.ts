type PresetActionOptions = Record<string, string | number | boolean>;

type PresetAction = {
  tool: number;
  options?: PresetActionOptions;
};

type PresetActions = {
  after_download?: PresetAction[];
};

type Preset = {
  id?: number;
  name: string;
  description: string;
  folder: string;
  template: string;
  cookies: string;
  cli: string;
  default: boolean;
  /** Higher values sort first. */
  priority: number;
  max_workers: number;
  actions: PresetActions;
};

type PresetRequest = {
  name: string;
  description?: string;
  folder?: string;
  template?: string;
  cookies?: string;
  cli?: string;
  priority?: number;
  max_workers?: number;
  actions?: PresetActions;
};

export type { Preset, PresetAction, PresetActionOptions, PresetActions, PresetRequest };
