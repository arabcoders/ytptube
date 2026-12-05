import type { Preset, PresetAction, PresetActionOptions, PresetActions } from '~/types/presets';
import type { ToolboxTool } from '~/types/toolbox';
import { encode } from '~/utils';

export const MAX_PRESET_WORKERS = 1000;
const STABLE_TOOL_KEY_VERSION = '2.8';

export const isPresetWorkerLimit = (value: unknown): value is number =>
  typeof value === 'number' && Number.isInteger(value) && value >= 0 && value <= MAX_PRESET_WORKERS;

export const normalizePresetActions = (actions?: PresetActions | null): PresetActions => {
  const afterDownload = (actions?.after_download ?? [])
    .filter((action) => Number.isInteger(action.tool) && action.tool > 0)
    .map((action) => ({
      tool: action.tool,
      ...(action.options && Object.keys(action.options).length
        ? { options: { ...action.options } }
        : {}),
    }));

  return afterDownload.length ? { after_download: afterDownload } : {};
};

export const movePresetAction = <T>(items: readonly T[], from: number, to: number): T[] => {
  if (from === to || from < 0 || to < 0 || from >= items.length || to >= items.length) {
    return [...items];
  }

  const next = [...items];
  const [moved] = next.splice(from, 1);
  if (moved !== undefined) {
    next.splice(to, 0, moved);
  }

  return next;
};

export type PresetActionImport = {
  ref: string;
  tool?: number;
  options?: PresetActionOptions;
};

const isRecord = (value: unknown): value is Record<string, unknown> =>
  typeof value === 'object' && value !== null && !Array.isArray(value);

const parseActionOptions = (value: unknown): PresetActionOptions | undefined | null => {
  if (value === undefined) return undefined;
  if (!isRecord(value)) return null;
  const entries = Object.entries(value);
  if (!entries.every(([, item]) => ['string', 'number', 'boolean'].includes(typeof item)))
    return null;
  return entries.length ? (Object.fromEntries(entries) as PresetActionOptions) : undefined;
};

export const parsePresetActions = (
  actions: unknown,
  version: string | undefined,
  tools: readonly Pick<ToolboxTool, 'id' | 'key'>[],
): PresetActionImport[] | null => {
  if (!isRecord(actions)) return null;
  const afterDownload = actions.after_download;
  if (afterDownload === undefined) return [];
  if (!Array.isArray(afterDownload)) return null;

  const imported: PresetActionImport[] = [];
  const stable = version === STABLE_TOOL_KEY_VERSION;
  for (const item of afterDownload) {
    if (!isRecord(item) || typeof item.tool !== 'string' || !item.tool) return null;
    const options = parseActionOptions(item.options);
    if (options === null) return null;
    const tool = stable ? tools.find((candidate) => candidate.key === item.tool)?.id : undefined;
    imported.push({
      ref: item.tool,
      ...(tool === undefined ? {} : { tool }),
      ...(options === undefined ? {} : { options }),
    });
  }
  return imported;
};

export const exportPreset = (
  item: Preset,
  tools: readonly Pick<ToolboxTool, 'id' | 'key'>[] = [],
): string | { missing: number } => {
  const excludedKeys = ['id', 'default', 'raw', 'cookies', 'toggle_description', 'actions'];
  const userData = Object.fromEntries(
    Object.entries(item).filter(
      ([key, value]) =>
        !excludedKeys.includes(key) && (value || (key === 'max_workers' && value === 0)),
    ),
  );

  const actions = item.actions?.after_download;
  if (!actions?.length) return encode({ ...userData, _type: 'preset', _version: '2.6' });

  const keys = new Map(tools.map(({ id, key }) => [id, key]));
  const afterDownload: (Omit<PresetAction, 'tool'> & { tool: string })[] = [];
  for (const { tool, options } of actions) {
    const key = keys.get(tool);
    if (key === undefined) return { missing: tool };
    afterDownload.push({
      tool: key,
      ...(options && Object.keys(options).length ? { options } : {}),
    });
  }

  return encode({
    ...userData,
    actions: { after_download: afterDownload },
    _type: 'preset',
    _version: STABLE_TOOL_KEY_VERSION,
  });
};
