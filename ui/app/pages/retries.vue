<template>
  <main class="w-full min-w-0 max-w-full space-y-6">
    <PageHeader v-bind="pageShell">
      <template #actions>
        <UButton
          v-if="rules.length"
          color="neutral"
          :variant="showFilter ? 'soft' : 'outline'"
          size="sm"
          icon="i-lucide-filter"
          @click="showFilter = !showFilter"
        >
          {{ t('common.filter') }}
        </UButton>

        <UButton color="primary" variant="solid" size="sm" icon="i-lucide-plus" @click="edit()">
          {{ t('common.add') }}
        </UButton>

        <UButton
          color="neutral"
          variant="outline"
          size="sm"
          icon="i-lucide-play"
          @click="preview = true"
        >
          {{ t('common.test') }}
        </UButton>
        <UButton
          color="neutral"
          variant="outline"
          size="sm"
          icon="i-lucide-refresh-cw"
          :loading="loading"
          :disabled="loading"
          @click="refresh()"
        >
          {{ t('common.refresh') }}
        </UButton>

        <UInput
          v-if="showFilter && rules.length"
          id="filter"
          v-model="query"
          type="search"
          autofocus
          :placeholder="t('common.filterDisplayedContent')"
          icon="i-lucide-filter"
          size="sm"
          class="order-last w-full sm:order-first sm:w-80"
        />
      </template>
    </PageHeader>

    <RetrySettings ref="settings" />

    <section class="space-y-4" :aria-label="t('retries.title')" :aria-busy="loading">
      <UAlert
        v-if="error"
        color="error"
        variant="soft"
        icon="i-lucide-circle-alert"
        :title="error"
      />

      <div v-if="filteredRules.length" class="ytp-card divide-y divide-default">
        <article
          v-for="rule in filteredRules"
          :key="rule.id"
          class="grid min-w-0 gap-4 p-4 sm:p-5 xl:grid-cols-[minmax(0,0.85fr)_minmax(0,1.5fr)_auto]"
        >
          <div class="min-w-0 space-y-2">
            <h2 class="min-w-0">
              <button
                type="button"
                class="block w-full text-start text-base font-semibold text-highlighted"
                @click="toggleExpand(rule.id, 'name', $event)"
              >
                <span :class="expandClass(rule.id, 'name')">{{ rule.name }}</span>
              </button>
            </h2>

            <div class="flex flex-wrap items-center gap-x-4 gap-y-2 text-xs text-toned">
              <UButton
                color="neutral"
                size="xs"
                variant="outline"
                :aria-pressed="rule.enabled"
                :disabled="busy"
                @click="toggle(rule)"
              >
                <UIcon
                  name="i-lucide-power"
                  class="size-3.5"
                  :class="rule.enabled ? 'text-success' : 'text-error'"
                />
                {{ rule.enabled ? t('common.enabled') : t('common.disabled') }}
              </UButton>
              <span class="inline-flex items-center gap-1.5">
                <UIcon name="i-lucide-list-ordered" class="size-3.5" />
                {{ t('presets.priority', { priority: rule.priority }) }}
              </span>
              <span class="inline-flex items-center gap-1">
                <UIcon name="i-lucide-hash" class="size-3.5" />
                {{ rule.id }}
              </span>
            </div>
          </div>

          <dl
            class="grid min-w-0 gap-x-6 gap-y-3 text-sm text-default wrap-anywhere sm:grid-cols-2"
          >
            <div class="min-w-0 space-y-1 sm:col-span-2">
              <dt class="flex flex-wrap items-center gap-1.5 text-xs text-muted">
                <UIcon name="i-lucide-circle-alert" class="size-3.5 shrink-0" />
                {{ t('retries.pattern') }}
                <UBadge v-if="rule.regex" color="neutral" variant="soft" size="sm">
                  {{ t('retries.regex') }}
                </UBadge>
              </dt>
              <dd>
                <button
                  type="button"
                  class="block w-full text-start select-text"
                  @click="toggleExpand(rule.id, 'pattern', $event)"
                >
                  <span :class="expandClass(rule.id, 'pattern')" dir="ltr">{{ rule.pattern }}</span>
                </button>
              </dd>
            </div>

            <div class="min-w-0 space-y-1">
              <dt class="flex items-center gap-1.5 text-xs text-muted">
                <UIcon name="i-lucide-globe" class="size-3.5 shrink-0" />
                {{ t('common.extractor') }}
              </dt>
              <dd>{{ rule.extractor || t('common.all') }}</dd>
            </div>

            <RetryDetails
              :attempts="rule.attempts"
              :delays="rule.delays"
              :fresh="rule.fresh"
              :defaults="defaults"
            />

            <div v-if="rule.description" class="min-w-0 space-y-1 sm:col-span-2">
              <dt class="flex items-center gap-1.5 text-xs text-muted">
                <UIcon name="i-lucide-message-square-text" class="size-3.5 shrink-0" />
                {{ t('common.description') }}
              </dt>
              <dd>
                <button
                  type="button"
                  class="block w-full text-start"
                  @click="toggleExpand(rule.id, 'description', $event)"
                >
                  <span :class="expandClass(rule.id, 'description')">{{ rule.description }}</span>
                </button>
              </dd>
            </div>

            <div v-if="rule.conditions.length" class="min-w-0 space-y-1 sm:col-span-2">
              <dt class="flex items-center gap-1.5 text-xs text-muted">
                <UIcon name="i-lucide-filter" class="size-3.5 shrink-0" />
                <NuxtLink to="/conditions" class="hover:text-primary hover:underline">
                  {{ t('app.nav.labels.conditions') }} ({{ rule.conditions.length }})
                </NuxtLink>
              </dt>
              <dd class="flex flex-wrap gap-2">
                <UBadge
                  v-for="condition in rule.conditions"
                  :key="condition.id"
                  variant="soft"
                  class="whitespace-normal"
                >
                  {{ condition.name }}
                </UBadge>
              </dd>
            </div>
          </dl>

          <div class="flex items-center justify-end gap-1.5 self-start">
            <UTooltip :text="t('common.edit')">
              <UButton
                color="neutral"
                variant="outline"
                size="sm"
                icon="i-lucide-pencil"
                :aria-label="t('common.editTitle', { name: rule.name })"
                :disabled="busy"
                @click="edit(rule, rule.id)"
              >
                {{ t('common.edit') }}
              </UButton>
            </UTooltip>
            <UDropdownMenu :items="actions(rule)" :modal="false" :content="{ align: 'end' }">
              <UButton
                color="neutral"
                variant="ghost"
                size="sm"
                icon="i-lucide-ellipsis"
                square
                :aria-label="`${t('common.actions')}: ${rule.name}`"
                :disabled="busy"
              />
            </UDropdownMenu>
          </div>
        </article>
      </div>
      <UAlert
        v-if="loading"
        color="info"
        variant="soft"
        icon="i-lucide-loader-circle"
        :title="t('common.loading')"
        :ui="{ icon: 'animate-spin' }"
      />
      <UEmpty
        v-else-if="query && !filteredRules.length && !error"
        size="sm"
        icon="i-lucide-search"
        :title="t('common.noResults')"
        :description="t('common.noResultsFor', { query })"
      />
      <UEmpty
        v-else-if="!rules.length && !error"
        :title="t('common.noItems')"
        :description="t('common.empty')"
        size="sm"
      >
        <template #leading>
          <KodamaPose pose="developer" class="w-24" />
        </template>
      </UEmpty>
      <div v-if="paging && paging.total_pages > 1" class="flex justify-end">
        <UPagination
          :page="paging.page"
          :total="paging.total"
          :items-per-page="paging.per_page"
          :disabled="loading"
          show-edges
          :sibling-count="0"
          size="sm"
          @update:page="load"
        />
      </div>
    </section>

    <details v-if="rules.length && !query" class="text-sm">
      <summary class="w-fit cursor-pointer font-medium text-toned">
        {{ t('common.usageNotes') }}
      </summary>
      <ul class="mt-3 list-disc space-y-2 ps-5 text-toned">
        <li>{{ t('retries.precedence') }}</li>
        <li>{{ t('retries.repeat') }}</li>
        <li>{{ t('conditions.retryHelp') }}</li>
      </ul>
    </details>

    <RetryForm
      v-if="editor"
      v-bind="editor"
      open
      :defaults="defaults"
      :revision="revision"
      @update:open="editor = undefined"
      @saved="load()"
    />
    <RetryPreview v-if="preview" v-model:open="preview" :revision="revision" />
  </main>
</template>

<script setup lang="ts">
import type { DropdownMenuItem } from '@nuxt/ui';
import RetryForm from '~/components/RetryForm.vue';
import RetryPreview from '~/components/RetryPreview.vue';
import RetrySettings from '~/components/RetrySettings.vue';
import { useRetries } from '~/composables/useRetries';
import type { Pagination } from '~/types/responses';
import type { RetryInput, RetryRule } from '~/types/retries';
import type { WSEP } from '~/types/sockets';
import { copyText, deepIncludes, to_api_error } from '~/utils';
import { defaultLabels, exportRetry } from '~/utils/retries';

const { t } = useI18n();
const pageShell = usePageShell('retries');
const { toggleExpand, expandClass } = useExpandableMeta();
const retries = useRetries();
const socket = useAppSocket();
const box = useConfirm();
const toast = useNotification();
const rules = ref<RetryRule[]>([]);
const showFilter = ref(false);
const query = ref('');
const filteredRules = computed(() =>
  query.value ? rules.value.filter((rule) => deepIncludes(rule, query.value)) : rules.value,
);
const paging = ref<Pagination>();
const loading = ref(false);
const error = ref('');
const busy = ref(false);
const editor = ref<{ initial: Partial<RetryInput>; id?: number }>();
const preview = ref(false);
const revision = ref(0);
const settings = useTemplateRef('settings');
const defaults = computed(() => defaultLabels(settings.value?.current?.values, t));
let requestId = 0;
let page = 1;

const load = async (target = page): Promise<void> => {
  page = target;
  const id = ++requestId;
  loading.value = true;
  error.value = '';
  try {
    const { items, pagination } = await retries.list(target);
    if (id !== requestId) return;
    rules.value = items;
    paging.value = pagination;
    page = pagination.page;
  } catch (reason) {
    if (id === requestId) error.value = to_api_error(reason).message;
  } finally {
    if (id === requestId) loading.value = false;
  }
};

const refresh = (event?: WSEP['config_update' | 'connect']) => {
  const feature = event?.data?.feature;
  if (feature && !['settings', 'conditions', 'retries'].includes(feature)) return;
  revision.value++;
  if (!feature || feature === 'settings') void settings.value?.load();
  if (feature !== 'settings') void load();
};

const edit = (initial: Partial<RetryInput> = {}, id?: number) => {
  editor.value = { initial, id };
};

watch(showFilter, (visible) => {
  if (!visible) query.value = '';
});

const toggle = async (rule: RetryRule) => {
  busy.value = true;
  try {
    await retries.patch(rule.id, { enabled: !rule.enabled });
    await load();
  } catch (reason) {
    toast.error(to_api_error(reason).message);
  } finally {
    busy.value = false;
  }
};

const remove = async (rule: RetryRule) => {
  if (rule.conditions.length) {
    await box.alert(
      t('retries.linked', { names: rule.conditions.map((item) => item.name).join(', ') }),
    );
    return;
  }
  if (!(await box.confirm(t('common.deleteNamedConfirm', { name: rule.name })))) return;
  busy.value = true;
  try {
    await retries.remove(rule.id);
    toast.success(t('common.crudDeleted', { type: t('retries.rule') }));
    await load();
  } catch (reason) {
    const failure = to_api_error(reason);
    toast.error(failure.message);
    if (failure.status === 409) await load();
  } finally {
    busy.value = false;
  }
};

const actions = (rule: RetryRule): DropdownMenuItem[][] => [
  [
    {
      label: t('common.duplicate'),
      icon: 'i-lucide-copy',
      onSelect: () => edit({ ...rule, name: '' }),
    },
    {
      label: t('common.exportItem'),
      icon: 'i-lucide-file-up',
      onSelect: () => copyText(exportRetry(rule)),
    },
  ],
  [
    {
      label: t('common.delete'),
      icon: 'i-lucide-trash',
      color: 'error',
      onSelect: () => void remove(rule),
    },
  ],
];

onMounted(() => {
  const pending = retries.takeDraft();
  if (pending) edit(pending);
  socket.on(['config_update', 'connect'], refresh);
  void load();
});
onScopeDispose(() => socket.off(['config_update', 'connect'], refresh));
</script>
