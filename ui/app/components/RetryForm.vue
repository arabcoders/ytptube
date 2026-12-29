<template>
  <UModal
    :open="open"
    :title="id ? t('common.editTitle', { name: initial.name ?? '' }) : t('retries.create')"
    :description="t('retries.description')"
    :dismissible="!saving"
    :close="!saving"
    :ui="{
      content: 'w-full sm:max-w-6xl',
      header: 'shrink-0',
      wrapper: 'min-w-0 pe-8 wrap-anywhere',
      body: 'max-h-[85vh] overflow-y-auto p-4 sm:p-6',
    }"
    @update:open="guard.handleOpenChange"
  >
    <template #body>
      <form id="retryForm" autocomplete="off" class="space-y-6" @submit.prevent="save">
        <FormSubmitError :message="submission.message.value" @dismiss="submission.clear" />

        <details :open="!id && !initial.pattern" class="ytp-card-padded-lg">
          <summary class="w-fit cursor-pointer text-sm font-semibold text-highlighted">
            {{ t('common.import') }}
          </summary>
          <UFormField
            class="mt-4 w-full"
            :label="t('common.importString')"
            :help="t('common.importStringDesc')"
          >
            <UFieldGroup size="lg" class="w-full">
              <UInput
                id="import_string"
                v-model="importString"
                dir="ltr"
                class="w-full min-w-0 flex-1"
                :disabled="saving"
                @keydown.enter.prevent="importItem"
              />
              <UButton
                type="button"
                color="neutral"
                variant="outline"
                icon="i-lucide-import"
                :disabled="!importString.trim() || saving"
                @click="importItem"
              >
                {{ t('common.import') }}
              </UButton>
            </UFieldGroup>
          </UFormField>
        </details>

        <fieldset
          class="ytp-card-padded-lg grid gap-4 sm:grid-cols-[minmax(0,1fr)_8rem_auto]"
          :disabled="saving"
        >
          <UFormField class="min-w-0" :label="t('common.name')" required :error="fields.name">
            <UInput id="name" v-model="draft.name" size="lg" required class="w-full" />
          </UFormField>
          <UFormField class="min-w-0" :label="t('common.priority')" :error="fields.priority">
            <UInput
              id="priority"
              v-model.number="draft.priority"
              type="number"
              size="lg"
              required
              class="w-full"
            />
          </UFormField>
          <UFormField :label="t('common.enabled')">
            <div class="flex min-h-11 items-center">
              <USwitch
                v-model="draft.enabled"
                :aria-label="t('common.enabled')"
                :label="draft.enabled ? t('common.yesLabel') : t('common.noLabel')"
              />
            </div>
          </UFormField>
          <UFormField
            :label="t('common.description')"
            class="sm:col-span-3"
            :error="fields.description"
          >
            <UTextarea
              id="description"
              v-model="draft.description"
              :rows="3"
              size="lg"
              color="neutral"
              class="w-full"
            />
          </UFormField>
        </fieldset>

        <fieldset class="ytp-card-padded-lg grid min-w-0 gap-4 sm:grid-cols-2" :disabled="saving">
          <UFormField :label="t('common.extractor')" :error="fields.extractor">
            <UInput
              v-model="draft.extractor"
              size="lg"
              icon="i-lucide-globe"
              :placeholder="t('common.all')"
              class="w-full"
              dir="ltr"
            />
          </UFormField>
          <USwitch v-model="draft.regex" :label="t('retries.regex')" class="self-center" />
          <UFormField
            :label="t('retries.pattern')"
            class="sm:col-span-2"
            :error="fields.pattern"
            required
          >
            <template #hint>
              <UButton
                type="button"
                icon="i-lucide-play"
                color="neutral"
                variant="outline"
                size="sm"
                class="whitespace-normal"
                :disabled="saving"
                @click="openTest"
              >
                {{ t('retries.testPattern') }}
              </UButton>
            </template>
            <UTextarea
              v-model="draft.pattern"
              size="lg"
              required
              :rows="3"
              dir="ltr"
              class="w-full"
              :ui="{ base: 'font-mono' }"
            />
          </UFormField>
        </fieldset>

        <fieldset class="ytp-card-padded-lg grid min-w-0 gap-4 sm:grid-cols-2" :disabled="saving">
          <UFormField
            :label="t('retries.attempts')"
            :help="t('retries.attemptsHelp')"
            :error="fields.attempts"
          >
            <UInput
              v-model.number.nullable="draft.attempts"
              size="lg"
              icon="i-lucide-repeat"
              type="number"
              min="0"
              :placeholder="defaults.attempts"
              class="w-full"
            />
          </UFormField>
          <UFormField :label="t('retries.fresh')" :error="fields.fresh">
            <USelect
              v-model="fresh"
              :items="freshOptions"
              size="lg"
              icon="i-lucide-rotate-ccw"
              class="w-full"
              :disabled="saving"
            />
          </UFormField>
          <UFormField
            class="sm:col-span-2"
            :label="`${t('retries.delay')} (${t('common.secAbbr')})`"
            :description="t('retries.repeat')"
            :help="draft.delays.length ? delayLabel(draft.delays, t) : defaults.delay"
            :error="fields.delays"
          >
            <UInput
              v-model="delays"
              size="lg"
              icon="i-lucide-clock"
              class="w-full"
              dir="ltr"
              placeholder="60, 300, 900"
              pattern="\s*\d+(\s*,\s*\d+)*\s*"
            />
          </UFormField>
        </fieldset>
      </form>
    </template>
    <template #footer>
      <div class="flex w-full flex-col-reverse gap-2 sm:flex-row sm:justify-end">
        <UButton
          type="button"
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
          form="retryForm"
          color="primary"
          icon="i-lucide-save"
          class="justify-center"
          :disabled="saving || !draft.name.trim() || !draft.pattern.trim()"
          :loading="saving"
        >
          {{ t('common.save') }}
        </UButton>
      </div>
    </template>
  </UModal>
  <UModal
    v-model:open="testing"
    :title="t('retries.testPattern')"
    :dismissible="!busy"
    :close="!busy"
    :ui="{ content: 'w-full sm:max-w-5xl' }"
  >
    <template #body>
      <form
        id="patternTestForm"
        class="space-y-5"
        autocomplete="off"
        @submit.stop.prevent="runTest"
      >
        <FormSubmitError :message="test.message.value" @dismiss="test.clear" />
        <UFormField :label="t('common.extractor')" :hint="draft.extractor || t('common.all')">
          <UInput
            v-model="sample.extractor"
            icon="i-lucide-globe"
            size="lg"
            class="w-full"
            dir="ltr"
            :disabled="busy"
          />
        </UFormField>
        <UFormField :label="t('common.error')" required>
          <UTextarea
            v-model="sample.error"
            :rows="3"
            size="lg"
            class="w-full"
            dir="ltr"
            :disabled="busy"
            required
          />
        </UFormField>
        <UFormField :label="t('retries.pattern')" :error="test.fields.value.pattern" required>
          <template #hint>
            <USwitch v-model="draft.regex" :label="t('retries.regex')" :disabled="busy" />
          </template>
          <UTextarea
            v-model="draft.pattern"
            dir="ltr"
            :rows="3"
            size="lg"
            :disabled="busy"
            class="w-full"
            :ui="{ base: 'font-mono' }"
            required
          />
        </UFormField>
        <UAlert
          role="status"
          variant="soft"
          :color="matched === null ? 'neutral' : matched ? 'success' : 'error'"
          :icon="
            matched === null ? 'i-lucide-circle-help' : matched ? 'i-lucide-check' : 'i-lucide-x'
          "
          :title="
            matched === null
              ? t('common.notTested')
              : matched
                ? t('common.matched')
                : t('common.notMatched')
          "
        />
      </form>
    </template>
    <template #footer>
      <div class="flex w-full flex-col-reverse gap-2 sm:flex-row sm:justify-end">
        <UButton
          type="submit"
          form="patternTestForm"
          icon="i-lucide-play"
          class="justify-center"
          :loading="busy"
          :disabled="busy || !sample.error.trim() || !draft.pattern.trim()"
        >
          {{ t('common.test') }}
        </UButton>
      </div>
    </template>
  </UModal>
</template>

<script setup lang="ts">
import { useRetries } from '~/composables/useRetries';
import type { RetryInput, RetryLabels } from '~/types/retries';
import { delayLabel, importRetry, retryInput } from '~/utils/retries';

const open = defineModel<boolean>('open', { required: true });
const props = defineProps<{
  initial: Partial<RetryInput>;
  id?: number;
  defaults: RetryLabels;
}>();
const emit = defineEmits<{ saved: [] }>();
const { t } = useI18n();
const retries = useRetries();
const box = useConfirm();
const importString = ref('');
const toast = useNotification();
const submission = useFormSubmit();
const fields = submission.fields;
const initial = retryInput(props.initial);
const delays = ref(initial.delays.join(', '));
const draft = reactive({
  ...initial,
  get delays() {
    return delays.value ? delays.value.split(',').map(Number) : [];
  },
});
const testing = ref(false);
const busy = ref(false);
const test = useFormSubmit();
const matched = ref<boolean | null>(null);
const sample = reactive({ extractor: '', error: '' });
let firstTest = true;
const openTest = () => {
  if (firstTest) {
    sample.extractor = draft.extractor;
    sample.error = draft.regex ? '' : draft.pattern;
    firstTest = false;
  }
  testing.value = true;
};

watch([sample, () => draft.pattern, () => draft.regex, () => draft.extractor], () => {
  matched.value = null;
  test.clear();
});

const runTest = async () => {
  if (busy.value) return;
  busy.value = true;
  matched.value = null;
  const result = await test.run(() => retries.testPattern(sample, draft));
  matched.value = result?.status ?? null;
  busy.value = false;
};

const saving = ref(false);
const { isDirty, markClean } = useDirtyState(draft);
markClean();
const guard = useDirtyCloseGuard(open, {
  dirty: computed(() => isDirty.value || !!importString.value),
  preferenceKey: 'retries',
});

const importItem = async () => {
  submission.clear();
  const item = importRetry(importString.value);
  if (!item) {
    submission.setError(new Error(t('errors.INVALID', { field: t('common.importString') })));
    return;
  }
  if ((isDirty.value || initial.pattern) && !(await box.confirm(t('common.overwriteFormDesc')))) {
    return;
  }

  const { delays: schedule, ...values } = item;
  Object.assign(draft, values);
  delays.value = schedule.join(', ');
  importString.value = '';
};

const freshOptions = computed(() => [
  { label: props.defaults.fresh, value: 'default' },
  { label: t('common.yesLabel'), value: 'yes' },
  { label: t('common.noLabel'), value: 'no' },
]);
const fresh = computed({
  get: () => (draft.fresh === null ? 'default' : draft.fresh ? 'yes' : 'no'),
  set: (value: string) => {
    draft.fresh = value === 'default' ? null : value === 'yes';
  },
});

const save = async () => {
  if (saving.value) return;
  saving.value = true;
  const result = await submission.run(() =>
    props.id ? retries.replace(props.id, draft) : retries.create(draft),
  );
  saving.value = false;
  if (!result) return;
  toast.success(
    props.id
      ? t('common.crudUpdated', { type: t('retries.rule'), name: result.name })
      : t('common.crudCreated', { type: t('retries.rule') }),
  );
  open.value = false;
  emit('saved');
};
</script>
