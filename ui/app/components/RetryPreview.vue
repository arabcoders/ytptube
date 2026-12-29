<template>
  <UModal
    v-model:open="open"
    :title="t('common.test')"
    :description="t('retries.precedence')"
    :dismissible="!busy"
    :ui="{
      content: 'w-full sm:max-w-5xl',
      header: 'shrink-0',
      wrapper: 'min-w-0 pe-8 wrap-anywhere',
      body: 'max-h-[85vh] overflow-y-auto p-4 sm:p-6',
    }"
  >
    <template #body>
      <form id="retryTestForm" class="space-y-5" autocomplete="off" @submit.prevent="run">
        <FormSubmitError :message="submission.message.value" @dismiss="submission.clear" />
        <div class="grid gap-4 sm:grid-cols-2">
          <UFormField :label="t('common.extractor')">
            <UInput
              v-model="sample.extractor"
              icon="i-lucide-globe"
              size="lg"
              class="w-full"
              dir="ltr"
              :disabled="busy"
            />
          </UFormField>
          <UFormField :label="t('retries.attempt')" required>
            <USelectMenu
              v-model="sample.attempt"
              v-model:search-term="search"
              :items="options"
              value-key="value"
              icon="i-lucide-repeat"
              size="lg"
              class="w-full"
              :disabled="busy"
            />
          </UFormField>
        </div>
        <UFormField required>
          <template #label>
            <span class="inline-flex items-center gap-2 align-middle">
              <UIcon name="i-lucide-circle-alert" class="size-4 text-toned" />
              <span class="font-semibold text-default">{{ t('common.error') }}</span>
            </span>
          </template>
          <UTextarea
            v-model="sample.error"
            :rows="3"
            size="lg"
            class="w-full"
            required
            dir="ltr"
            :disabled="busy"
          />
        </UFormField>

        <UAlert
          role="status"
          variant="soft"
          :color="!result ? 'neutral' : result.status === 'eligible' ? 'success' : 'warning'"
          :icon="
            !result
              ? 'i-lucide-circle-help'
              : result.status === 'eligible'
                ? 'i-lucide-check'
                : 'i-lucide-triangle-alert'
          "
          :title="result ? t(`retries.status.${result.status}`) : t('common.notTested')"
        />

        <dl
          v-if="result?.rule"
          class="ytp-card-padded-lg grid gap-x-6 gap-y-3 text-sm text-default wrap-anywhere sm:grid-cols-2"
        >
          <div class="min-w-0 space-y-1">
            <dt class="flex items-center gap-1.5 text-xs text-muted">
              <UIcon name="i-lucide-badge-check" class="size-3.5 shrink-0" />
              {{ t('retries.rule') }}
            </dt>
            <dd class="font-semibold">
              <bdi>{{ result.rule.name }}</bdi>
            </dd>
          </div>
          <div class="min-w-0 space-y-1">
            <dt class="flex items-center gap-1.5 text-xs text-muted">
              <UIcon name="i-lucide-list-ordered" class="size-3.5 shrink-0" />
              {{ t('common.priority') }}
            </dt>
            <dd>{{ result.priority }}</dd>
          </div>
          <RetryDetails
            preview
            :attempts="result.limit"
            :delays="[result.delay]"
            :fresh="result.fresh"
          />
          <div class="min-w-0 space-y-1">
            <dt class="flex items-center gap-1.5 text-xs text-muted">
              <UIcon name="i-lucide-filter" class="size-3.5 shrink-0" />
              {{ t('conditions.condition') }}
            </dt>
            <dd>{{ result.condition?.name ?? t('common.notAvailable') }}</dd>
          </div>
        </dl>
      </form>
    </template>

    <template #footer>
      <div class="flex w-full flex-col-reverse gap-2 sm:flex-row sm:justify-end">
        <UButton
          type="submit"
          form="retryTestForm"
          color="primary"
          icon="i-lucide-play"
          class="justify-center"
          :loading="busy"
          :disabled="busy || !sample.error.trim()"
        >
          {{ t('common.test') }}
        </UButton>
      </div>
    </template>
  </UModal>
</template>

<script setup lang="ts">
import { useRetries } from '~/composables/useRetries';
import type { RetryResult } from '~/types/retries';
import { attemptOptions } from '~/utils/retries';

const open = defineModel<boolean>('open', { required: true });
const props = defineProps<{ attempts: number; revision: number }>();
const { t } = useI18n();
const retries = useRetries();
const submission = useFormSubmit();
const busy = ref(false);
const result = ref<RetryResult | null>(null);
const sample = reactive({ extractor: '', error: '', attempt: 1 });
const search = ref('');
const override = ref(0);
const limit = computed(() => Math.max(props.attempts, override.value));
const options = computed(() => attemptOptions(limit.value, sample.attempt, search.value, t));

watch(
  () => props.revision,
  async (revision) => {
    const rules = await submission.run(retries.all);
    if (rules && revision === props.revision) {
      override.value = rules.reduce(
        (max, rule) => (rule.enabled ? Math.max(max, rule.attempts ?? 0) : max),
        0,
      );
    }
  },
  { immediate: true },
);

watch(limit, (max) => {
  if (sample.attempt > max + 1) sample.attempt = 1;
});

watch([sample, () => props.revision], () => {
  result.value = null;
  submission.clear();
});

const run = async () => {
  if (busy.value) return;
  busy.value = true;
  const revision = props.revision;
  result.value = null;
  const response = await submission.run(() => retries.test({ ...sample }));
  if (revision === props.revision) result.value = response;
  busy.value = false;
};
</script>
