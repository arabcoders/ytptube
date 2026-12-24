import type { RetryDefaults } from '~/types/retries';
import { ensure_api_success, parse_api_response, request } from '~/utils';

type Groups = { retries: RetryDefaults };

export type Settings<G extends keyof Groups> = {
  values: Groups[G];
  sources: Record<keyof Groups[G], 'environment' | 'database' | 'default'>;
};

const get = async <G extends keyof Groups>(group: G): Promise<Settings<G>> => {
  const response = await request(`/api/settings/${group}`);
  await ensure_api_success(response);
  return parse_api_response<Settings<G>>(response.json());
};

const changes = <G extends keyof Groups>(current: Settings<G>, draft: Partial<Groups[G]>) => {
  const patch: Partial<Groups[G]> = {};
  for (const key of Object.keys(current.values) as (keyof Groups[G])[]) {
    if (current.sources[key] === 'environment' || draft[key] === undefined) continue;
    if (draft[key] !== current.values[key]) patch[key] = draft[key];
  }
  return patch;
};

const update = async <G extends keyof Groups>(
  group: G,
  current: Settings<G>,
  draft: Partial<Groups[G]>,
): Promise<Settings<G>> => {
  const patch = changes(current, draft);
  if (!Object.keys(patch).length) return current;

  const response = await request(`/api/settings/${group}`, {
    method: 'PATCH',
    body: JSON.stringify(patch),
  });
  await ensure_api_success(response);
  return parse_api_response<Settings<G>>(response.json());
};

export const useSettings = () => ({ get, changes, update });
