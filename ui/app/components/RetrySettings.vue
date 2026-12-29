<template>
  <UModal
    :open="open"
    :title="t('retries.defaults')"
    :dismissible="!saving"
    :close="!saving"
    @update:open="guard.handleOpenChange"
  >
    <UButton color="neutral" variant="outline" size="sm" icon="i-lucide-settings-2">
      {{ t('retries.defaults') }}
    </UButton>
    <template #body>
      <FormSubmitError :message="submission.message.value" @dismiss="submission.clear" />
      <form v-if="current && draft" id="retrySettings" class="space-y-5" @submit.prevent="save">
        <UFormField
          v-for="key in numericFields"
          :key="key"
          :label="
            key === 'attempts'
              ? t('retries.attempts')
              : `${t('retries.delay')} (${t('common.secAbbr')})`
          "
          :hint="source(key)"
          :help="key === 'attempts' ? t('retries.globalHelp') : retryDuration(draft.delay, t)"
          :error="submission.fields.value[key]"
        >
          <UInput
            v-model.number="draft[key]"
            :icon="key === 'attempts' ? 'i-lucide-repeat' : 'i-lucide-clock'"
            size="lg"
            type="number"
            min="0"
            required
            class="w-full"
            :disabled="saving || current.sources[key] === 'environment'"
          />
        </UFormField>
        <UFormField
          :label="t('retries.fresh')"
          :hint="source('fresh')"
          :error="submission.fields.value.fresh"
        >
          <div class="flex min-h-11 items-center">
            <USwitch
              v-model="draft.fresh"
              :aria-label="t('retries.fresh')"
              :label="draft.fresh ? t('common.yesLabel') : t('common.noLabel')"
              :disabled="saving || current.sources.fresh === 'environment'"
            />
          </div>
        </UFormField>
      </form>
      <p v-else-if="loading" class="text-sm text-muted">{{ t('common.loading') }}</p>
      <UButton v-else icon="i-lucide-refresh-cw" variant="outline" @click="load">
        {{ t('common.retry') }}
      </UButton>
    </template>
    <template #footer>
      <div class="flex w-full flex-col-reverse gap-2 sm:flex-row sm:justify-end">
        <UButton
          color="neutral"
          variant="outline"
          icon="i-lucide-x"
          class="justify-center"
          :disabled="saving"
          @click="guard.requestClose()"
        >
          {{ t('common.cancel') }}
        </UButton>
        <UButton
          type="submit"
          form="retrySettings"
          icon="i-lucide-save"
          class="justify-center"
          :disabled="!dirty || saving"
          :loading="saving"
        >
          {{ t('common.save') }}
        </UButton>
      </div>
    </template>
  </UModal>
</template>

<script setup lang="ts">
import { useSettings, type Settings } from '~/composables/useSettings';
import type { RetryDefaults } from '~/types/retries';
import { retryDuration } from '~/utils/retries';

const numericFields = ['attempts', 'delay'] as const;
const environment = { attempts: 'YTP_RETRY', delay: 'YTP_RETRY_DELAY', fresh: 'YTP_RETRY_FRESH' };
const { t } = useI18n();
const toast = useNotification();
const settings = useSettings();
const submission = useFormSubmit();
const current = ref<Settings<'retries'> | null>(null);
const draft = ref<RetryDefaults | null>(null);
const saving = ref(false);
const loading = ref(false);
const changes = computed(() =>
  current.value && draft.value ? settings.changes(current.value, draft.value) : {},
);
const dirty = computed(() => Object.keys(changes.value).length > 0);
const open = ref(false);
const guard = useDirtyCloseGuard(open, {
  dirty,
  preferenceKey: 'retries',
  onDiscard: () => {
    if (current.value) draft.value = { ...current.value.values };
    submission.clear();
  },
});
let requestId = 0;

const source = (key: keyof RetryDefaults) =>
  current.value?.sources[key] === 'environment'
    ? t('retries.locked', { variable: environment[key] })
    : undefined;

const load = async () => {
  const id = ++requestId;
  loading.value = true;
  try {
    const result = await settings.get('retries');
    if (id !== requestId) return;
    draft.value = { ...result.values, ...settings.changes(result, changes.value) };
    current.value = result;
    submission.clear();
  } catch (error) {
    if (id === requestId) submission.setError(error);
  } finally {
    if (id === requestId) loading.value = false;
  }
};

const save = async () => {
  const original = current.value;
  const values = draft.value;
  if (!original || !values || !dirty.value || saving.value) return;
  saving.value = true;
  const result = await submission.run(() => settings.update('retries', original, values));
  saving.value = false;
  if (!result) return;

  requestId++;
  loading.value = false;
  current.value = result;
  draft.value = { ...result.values };
  open.value = false;
  toast.success(t('retries.saved'));
};

onMounted(load);
defineExpose({ load, current });
</script>
