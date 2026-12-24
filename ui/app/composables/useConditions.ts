import { ref, readonly } from 'vue';

import { useNotification } from '~/composables/useNotification';
import { request, parse_list_response, parse_api_response, ensure_api_success } from '~/utils';
import type {
  Condition,
  ConditionTestRequest,
  ConditionTestResponse,
  Pagination,
  PortableCondition,
  RuleMapping,
} from '~/types/conditions';
import type { RetryRule } from '~/types/retries';
import type { APIResponse } from '~/types/responses';

const conditions = ref<Array<Condition>>([]);
const pagination = ref<Pagination>({
  page: 1,
  per_page: 50,
  total: 0,
  total_pages: 0,
  has_next: false,
  has_prev: false,
});
const isLoading = ref<boolean>(false);
const addInProgress = ref<boolean>(false);
const lastError = ref<string | null>(null);
// Test hook: rethrow request errors instead of returning fallback values.
const throwInstead = ref(false);

const { $i18n } = useNuxtApp();
const t = $i18n?.t ?? ((key: string) => key);

type Rule = Pick<RetryRule, 'id' | 'name'>;

const exportCondition = (condition: Condition, rules: Rule[]) => {
  const { name, filter, description, priority, enabled, cli, extras, retry_rules = [] } = condition;
  return {
    _type: retry_rules.length ? 'retry_condition' : 'condition',
    _version: retry_rules.length ? '1.3' : '1.2',
    name,
    filter,
    description,
    priority,
    enabled,
    cli,
    extras: Object.fromEntries(Object.entries(extras).filter(([key]) => key !== 'set_cookies')),
    retry_rules: retry_rules.length
      ? retry_rules.map((id) => {
          const rule = rules.find((rule) => rule.id === id);
          if (!rule) throw new Error(t('conditions.missingRule', { id }));
          return rule.name;
        })
      : undefined,
  };
};

const importCondition = (item: PortableCondition, rules: Rule[]) => {
  const { name, filter, description, priority, enabled, cli, extras, retry_rules = [] } = item;
  const missing: RuleMapping[] = [];
  const ids: number[] = [];
  if (!Array.isArray(retry_rules) || (item._type === 'retry_condition' && !retry_rules.length)) {
    throw new Error(t('conditions.invalidLinks'));
  }
  for (const link of retry_rules) {
    if (typeof link !== 'string' || !link.trim()) throw new Error(t('conditions.invalidLinks'));
    const rule = rules.find((rule) => rule.name === link);
    if (rule) ids.push(rule.id);
    else missing.push({ name: link });
  }
  return {
    item: { name, filter, description, priority, enabled, cli, extras, retry_rules: ids },
    missing,
  };
};

const sortConditions = (items: Array<Condition>): Array<Condition> => {
  return [...items].sort((a, b) => {
    if (a.priority === b.priority) {
      return a.name.localeCompare(b.name);
    }

    return b.priority - a.priority;
  });
};

const setError = (error: unknown): string => {
  const message = error instanceof Error ? error.message : t('common.unknownError');
  lastError.value = message;
  return message;
};

const handleError = (error: unknown): void => {
  const message = setError(error);
  useNotification().error(message);
};

const updateConditions = (condition: Condition): void => {
  const isNew = !conditions.value.some((item) => item.id === condition.id);
  conditions.value = sortConditions([
    ...conditions.value.filter((item) => item.id !== condition.id),
    condition,
  ]);
  if (isNew) {
    pagination.value.total++;
  }
};

const removeCondition = (id: number) => {
  const initialLength = conditions.value.length;
  conditions.value = conditions.value.filter((item) => item.id !== id);
  if (conditions.value.length < initialLength) {
    pagination.value.total = Math.max(0, pagination.value.total - 1);
  }
};

const loadConditions = async (
  page: number = 1,
  perPage: number | undefined = undefined,
): Promise<void> => {
  isLoading.value = true;
  try {
    let url = `/api/conditions/?page=${page}`;
    if (perPage !== undefined) {
      url += `&per_page=${perPage}`;
    }
    const response = await request(url);
    await ensure_api_success(response);

    const json = await response.json();
    const { items, pagination: paginationData } = await parse_list_response<Condition>(json);

    conditions.value = sortConditions(items);
    pagination.value = paginationData;
    lastError.value = null;
  } catch (error) {
    handleError(error);
    if (throwInstead.value) throw error;
  } finally {
    isLoading.value = false;
  }
};

const getCondition = async (id: number): Promise<Condition | null> => {
  try {
    const response = await request(`/api/conditions/${id}`);
    await ensure_api_success(response);

    const json = await response.json();
    const condition = await parse_api_response<Condition>(json);

    lastError.value = null;
    return condition;
  } catch (error) {
    handleError(error);
    if (throwInstead.value) throw error;
    return null;
  }
};

const createCondition = async (
  condition: Omit<Condition, 'id'>,
  callback?: (response: APIResponse<Condition>) => void,
): Promise<Condition | null> => {
  addInProgress.value = true;
  try {
    const response = await request('/api/conditions/', {
      method: 'POST',
      body: JSON.stringify(condition),
    });

    await ensure_api_success(response);

    const json = await response.json();
    const created = await parse_api_response<Condition>(json);

    updateConditions(created);
    useNotification().success(t('common.crudCreated', { type: t('conditions.condition') }));
    lastError.value = null;

    if (callback) {
      callback({ success: true, error: null, detail: null, data: created });
    }

    return created;
  } catch (error) {
    const errorMessage = error instanceof Error ? error.message : t('common.unknownError');
    setError(error);

    if (callback) {
      callback({ success: false, error: errorMessage, detail: error, data: undefined });
    }

    throw error;
  } finally {
    addInProgress.value = false;
  }
};

const updateCondition = async (
  id: number,
  condition: Condition,
  callback?: (response: APIResponse<Condition>) => void,
): Promise<Condition | null> => {
  addInProgress.value = true;
  try {
    if (condition.id) {
      condition.id = undefined;
    }
    const response = await request(`/api/conditions/${id}`, {
      method: 'PUT',
      body: JSON.stringify(condition),
    });

    await ensure_api_success(response);

    const json = await response.json();
    const updated = await parse_api_response<Condition>(json);

    updateConditions(updated);
    useNotification().success(
      t('common.crudUpdated', { type: t('conditions.condition'), name: updated.name }),
    );
    lastError.value = null;

    if (callback) {
      callback({ success: true, error: null, detail: null, data: updated });
    }

    return updated;
  } catch (error) {
    const errorMessage = error instanceof Error ? error.message : t('common.unknownError');
    setError(error);

    if (callback) {
      callback({ success: false, error: errorMessage, detail: error, data: undefined });
    }

    throw error;
  } finally {
    addInProgress.value = false;
  }
};

const patchCondition = async (
  id: number,
  patch: Partial<Condition>,
  callback?: (response: APIResponse<Condition>) => void,
): Promise<Condition | null> => {
  addInProgress.value = true;
  try {
    if (patch.id) {
      patch.id = undefined;
    }
    const response = await request(`/api/conditions/${id}`, {
      method: 'PATCH',
      body: JSON.stringify(patch),
    });

    await ensure_api_success(response);

    const json = await response.json();
    const updated = await parse_api_response<Condition>(json);

    updateConditions(updated);
    useNotification().success(
      t('common.crudUpdated', { type: t('conditions.condition'), name: updated.name }),
    );
    lastError.value = null;

    if (callback) {
      callback({ success: true, error: null, detail: null, data: updated });
    }

    return updated;
  } catch (error) {
    const errorMessage = error instanceof Error ? error.message : t('common.unknownError');
    setError(error);

    if (callback) {
      callback({ success: false, error: errorMessage, detail: error, data: undefined });
    }

    throw error;
  } finally {
    addInProgress.value = false;
  }
};

const deleteCondition = async (
  id: number,
  callback?: (response: APIResponse<boolean>) => void,
): Promise<boolean> => {
  try {
    const response = await request(`/api/conditions/${id}`, { method: 'DELETE' });
    await ensure_api_success(response);

    removeCondition(id);
    useNotification().success(t('common.crudDeleted', { type: t('conditions.condition') }));
    lastError.value = null;

    if (callback) {
      callback({ success: true, error: null, detail: null, data: true });
    }

    return true;
  } catch (error) {
    const errorMessage = error instanceof Error ? error.message : t('common.unknownError');
    handleError(error);

    if (callback) {
      callback({ success: false, error: errorMessage, detail: error, data: false });
    }

    if (throwInstead.value) throw error;
    return false;
  }
};

const testCondition = async (
  testRequest: ConditionTestRequest,
): Promise<ConditionTestResponse | null> => {
  try {
    const response = await request('/api/conditions/test/', {
      method: 'POST',
      body: JSON.stringify(testRequest),
    });

    await ensure_api_success(response);

    const json = await response.json();
    const result = await parse_api_response<ConditionTestResponse>(json);

    lastError.value = null;
    return result;
  } catch (error) {
    handleError(error);
    if (throwInstead.value) throw error;
    return null;
  }
};

const clearError = () => (lastError.value = null);
export const useConditions = () => ({
  conditions: readonly(conditions),
  pagination: readonly(pagination),
  isLoading: readonly(isLoading),
  addInProgress: readonly(addInProgress),
  lastError: readonly(lastError),
  loadConditions,
  getCondition,
  createCondition,
  updateCondition,
  patchCondition,
  deleteCondition,
  testCondition,
  exportCondition,
  importCondition,
  clearError,
  throwInstead,
});
