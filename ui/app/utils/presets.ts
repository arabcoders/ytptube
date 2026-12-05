import type { Preset, PresetAction, PresetActions } from '~/types/presets';
import type { ToolboxTool } from '~/types/toolbox';
import { encode } from '~/utils';

export const MAX_PRESET_WORKERS = 1000;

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

const exportToolName = (name: string): string => {
  const slug = name
    .normalize('NFKC')
    .toLowerCase()
    .replace(/[^\p{L}\p{N}]+/gu, '.')
    .replace(/^\.|\.$/g, '');
  return slug && !slug.startsWith('tool.') ? `tool.${slug}` : slug;
};

export const exportPreset = (
  item: Preset,
  tools: readonly Pick<ToolboxTool, 'id' | 'name'>[] = [],
): string | { missing: number } | { invalid: true } | { duplicate: string } => {
  const excludedKeys = ['id', 'default', 'raw', 'cookies', 'toggle_description', 'actions'];
  const userData = Object.fromEntries(
    Object.entries(item).filter(
      ([key, value]) =>
        !excludedKeys.includes(key) && (value || (key === 'max_workers' && value === 0)),
    ),
  );

  const actions = item.actions?.after_download;
  if (!actions?.length) return encode({ ...userData, _type: 'preset', _version: '2.6' });

  const names = tools.map(({ id, name }) => ({ id, key: exportToolName(name) }));
  const afterDownload: (Omit<PresetAction, 'tool'> & { tool: string })[] = [];
  for (const { tool, options } of actions) {
    const key = names.find(({ id }) => id === tool)?.key;
    if (key === undefined) return { missing: tool };
    if (!key) return { invalid: true };
    if (names.some(({ id, key: other }) => id !== tool && other === key)) return { duplicate: key };
    afterDownload.push({
      tool: key,
      ...(options && Object.keys(options).length ? { options } : {}),
    });
  }

  return encode({
    ...userData,
    actions: { after_download: afterDownload },
    _type: 'preset',
    _version: '2.7',
  });
};
