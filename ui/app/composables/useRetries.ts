import { useFormHandoff } from '~/composables/useFormHandoff';
import type { RetryInput, RetryResult, RetryRule, RetryTest } from '~/types/retries';
import type { StoreItem } from '~/types/store';
import { ensure_api_success, parse_api_response, parse_list_response, request } from '~/utils';
import { retryInput } from '~/utils/retries';

const list = async (page = 1) => {
  const response = await request(`/api/retries/?page=${page}`);
  await ensure_api_success(response);
  return parse_list_response<RetryRule>(response.json());
};

const all = async (): Promise<RetryRule[]> => {
  const rules: RetryRule[] = [];
  let page = 1;
  while (true) {
    const { items, pagination } = await list(page);
    rules.push(...items);
    if (!pagination.has_next) return rules;
    page++;
  }
};

const send = async <T>(path: string, method: string, data?: object): Promise<T> => {
  const response = await request(`/api/retries/${path}`, { method, body: JSON.stringify(data) });
  await ensure_api_success(response);
  return parse_api_response<T>(response.json());
};

export const useRetries = () => {
  const handoff = useFormHandoff<Pick<RetryInput, 'extractor' | 'pattern'>>('retry');

  const createRule = (item: Pick<StoreItem, 'extractor' | 'error'>): void => {
    handoff.set({ extractor: item.extractor ?? '', pattern: item.error ?? '' });
    void navigateTo('/retries');
  };

  return {
    list,
    all,
    create: (rule: RetryInput) => send<RetryRule>('', 'POST', retryInput(rule)),
    replace: (id: number, rule: RetryInput) => send<RetryRule>(String(id), 'PUT', retryInput(rule)),
    patch: (id: number, patch: Partial<RetryInput>) => send<RetryRule>(String(id), 'PATCH', patch),
    remove: (id: number) => send<RetryRule>(String(id), 'DELETE'),
    test: (input: RetryTest) => send<RetryResult>('test', 'POST', input),
    testPattern: (
      sample: Pick<RetryTest, 'error' | 'extractor'>,
      { pattern, regex, extractor }: RetryInput,
    ) =>
      send<{ status: boolean }>('test', 'POST', {
        ...sample,
        match: { pattern, regex, extractor },
      }),
    createRule,
    takeDraft: handoff.take,
  };
};
