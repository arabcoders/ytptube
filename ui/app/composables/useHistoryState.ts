import { computed, ref } from 'vue';

import { useNotification } from '~/composables/useNotification';
import { useYtpConfig } from '~/composables/useYtpConfig';
import { ensure_api_success, parse_list_response, request } from '~/utils';
import type { Pagination } from '~/types/responses';
import type { HistoryRetry, StoreItem } from '~/types/store';

type HistoryLoadOptions = {
  order?: 'ASC' | 'DESC';
  status?: string;
  perPage?: number;
};

const items = ref<StoreItem[]>([]);
const pagination = ref<Pagination>({
  page: 1,
  per_page: 50,
  total: 0,
  total_pages: 0,
  has_next: false,
  has_prev: false,
});
const isLoading = ref<boolean>(false);
const isLoaded = ref<boolean>(false);
const lastError = ref<string | null>(null);
const throwInstead = ref(false);
let loadId = 0;
let refreshPending = false;

const handleError = (error: unknown): void => {
  const message =
    error instanceof Error
      ? error.message
      : (useNuxtApp().$i18n?.t('common.unknownError') ?? 'common.unknownError');
  lastError.value = message;
  useNotification().error(message);
};

const pageSize = computed<number>(() => {
  const config = useYtpConfig();
  return Number(config.app.default_pagination || 50);
});

const buildQuery = (
  page: number,
  perPage: number,
  order: 'ASC' | 'DESC' = 'DESC',
  status?: string,
): string => {
  const params = new URLSearchParams({
    type: 'done',
    page: String(page),
    per_page: String(perPage),
    order,
  });

  if (status) {
    params.set('status', status);
  }

  return params.toString();
};

const load = async (page: number = 1, options: HistoryLoadOptions = {}): Promise<void> => {
  const { order = 'DESC', status, perPage = pageSize.value } = options;

  const id = ++loadId;
  refreshPending = false;
  isLoading.value = true;

  try {
    const response = await request(`/api/history?${buildQuery(page, perPage, order, status)}`);
    await ensure_api_success(response);

    const data = await response.json();
    const { items: loadedItems, pagination: paginationData } =
      await parse_list_response<StoreItem>(data);

    if (id !== loadId || refreshPending) return;
    items.value = loadedItems;
    pagination.value = paginationData;
    isLoaded.value = true;
    lastError.value = null;
  } catch (error) {
    if (id !== loadId || refreshPending) return;
    handleError(error);
    if (throwInstead.value) {
      throw error;
    }
  } finally {
    if (id === loadId) {
      isLoading.value = false;
      if (refreshPending) await load(page, options);
    }
  }
};

const reload = async (options: HistoryLoadOptions = {}): Promise<void> => {
  const targetPage = isLoaded.value ? pagination.value.page : 1;
  await load(targetPage, options);
};

const remove = async (
  options: {
    ids?: string[];
    status?: string;
    removeFile?: boolean;
  } = {},
): Promise<number> => {
  const { ids, status, removeFile = true } = options;

  if (!ids && !status) {
    throw new Error('Either ids or status filter must be provided');
  }

  try {
    const response = await request('/api/history', {
      method: 'DELETE',
      body: JSON.stringify({
        type: 'done',
        ids,
        status,
        remove_file: removeFile,
      }),
    });

    await ensure_api_success(response);

    const result = (await response.json()) as {
      deleted?: number;
      error?: string;
      message?: string;
    };

    if (result.error || result.message) {
      throw new Error(result.error || result.message);
    }

    return Number(result.deleted ?? 0);
  } catch (error) {
    handleError(error);
    if (throwInstead.value) {
      throw error;
    }
    return 0;
  }
};

const retry = async (options: { ids?: string[]; status?: string }): Promise<number> => {
  try {
    const response = await request('/api/history/retry', {
      method: 'POST',
      body: JSON.stringify(options),
    });
    await ensure_api_success(response);
    const result = (await response.json()) as { count?: number };
    return Number(result.count ?? 0);
  } catch (error) {
    handleError(error);
    return 0;
  }
};

const retryItem = async (item: StoreItem): Promise<void> => {
  await retry({ ids: [item._id] });
  await reload();
};

const retryLabel = (retry: HistoryRetry): string => {
  const { t } = useNuxtApp().$i18n;
  const parts = [t(`retries.status.${retry.status}`)];
  if (retry.rule) parts.push(retry.rule.name);
  parts.push(
    t('history.retryAttempts', { used: Math.max(0, retry.attempt - 1), limit: retry.limit }),
  );
  return parts.join(' · ');
};

const rename = async (item: StoreItem, newName: string): Promise<boolean> => {
  const trimmedName = newName.trim();
  if (!trimmedName || trimmedName === item.filename?.split('/').pop()) {
    return false;
  }

  try {
    const response = await request(`/api/history/${item._id}/rename`, {
      method: 'POST',
      body: JSON.stringify({ new_name: trimmedName }),
    });

    await ensure_api_success(response);

    const updated = (await response.json()) as StoreItem;
    const index = items.value.findIndex((entry) => entry._id === updated._id);

    if (index !== -1) {
      items.value = [...items.value.slice(0, index), updated, ...items.value.slice(index + 1)];
    }

    lastError.value = null;
    return true;
  } catch (error) {
    handleError(error);
    if (throwInstead.value) {
      throw error;
    }
    return false;
  }
};

const reset = (): void => {
  loadId++;
  refreshPending = false;
  isLoading.value = false;
  items.value = [];
  pagination.value = {
    page: 1,
    per_page: pageSize.value,
    total: 0,
    total_pages: 0,
    has_next: false,
    has_prev: false,
  };
  isLoaded.value = false;
  lastError.value = null;
};

const update = (id: string, data: StoreItem): void => {
  if (isLoading.value) refreshPending = true;
  const index = items.value.findIndex((item) => item._id === id);
  if (index === -1) return;
  items.value = [...items.value.slice(0, index), data, ...items.value.slice(index + 1)];
  if (data.status === 'error') void refresh();
};

const drop = (id: string): void => {
  if (isLoading.value) refreshPending = true;
  const index = items.value.findIndex((item) => item._id === id);
  if (index === -1) {
    return;
  }

  items.value = [...items.value.slice(0, index), ...items.value.slice(index + 1)];

  pagination.value.total = Math.max(0, pagination.value.total - 1);
  pagination.value.total_pages = Math.max(
    1,
    Math.ceil(pagination.value.total / pagination.value.per_page),
  );
  pagination.value.has_next = pagination.value.page < pagination.value.total_pages;
  pagination.value.has_prev = pagination.value.page > 1;
};

const upsert = (item: StoreItem): void => {
  if (isLoading.value) refreshPending = true;
  const existingIndex = items.value.findIndex((existing) => existing._id === item._id);

  if (existingIndex !== -1) {
    items.value = [
      item,
      ...items.value.slice(0, existingIndex),
      ...items.value.slice(existingIndex + 1),
    ];
    return;
  }

  items.value = [item, ...items.value];
  pagination.value.total++;

  if (items.value.length > pagination.value.per_page) {
    items.value = items.value.slice(0, pagination.value.per_page);
  }

  pagination.value.total_pages = Math.max(
    1,
    Math.ceil(pagination.value.total / pagination.value.per_page),
  );
  pagination.value.has_next = pagination.value.page < pagination.value.total_pages;
};

const refresh = async (): Promise<void> => {
  if (isLoading.value) {
    refreshPending = true;
  } else if (isLoaded.value) {
    await reload({ perPage: pagination.value.per_page });
  }
};

export const useHistoryState = () => {
  return {
    items,
    pagination,
    isLoading,
    isLoaded,
    lastError,
    pageSize,
    load,
    reload,
    remove,
    retry,
    retryItem,
    retryLabel,
    rename,
    reset,
    update,
    drop,
    upsert,
    refresh,
  };
};
