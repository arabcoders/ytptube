<template>
  <form id="presetForm" autocomplete="off" class="space-y-4" @submit.prevent="checkInfo">
    <FormSubmitError :message="action.message.value" @dismiss="action.clear" />
    <UAlert
      v-if="formError && hasFormContent"
      color="warning"
      variant="soft"
      icon="i-lucide-triangle-alert"
      :title="formError"
      class="ytp-form-alert"
    />

    <details :open="!reference" class="ytp-card-padded-lg">
      <summary class="w-fit cursor-pointer text-sm font-semibold text-highlighted">
        {{ t('common.import') }}
      </summary>
      <div class="mt-4 grid gap-4 sm:grid-cols-2">
        <UFormField
          class="min-w-0"
          :label="t('common.importPreset')"
          :help="t('common.importPresetDesc')"
        >
          <USelectMenu
            v-model="selectedPreset"
            :items="importPresetItems"
            :placeholder="t('common.selectPreset')"
            value-key="value"
            label-key="label"
            color="neutral"
            size="lg"
            class="w-full"
            :ui="{ content: 'min-w-[13rem]', item: 'ps-6' }"
            :search-input="{ placeholder: t('common.searchPresets') }"
            :disabled="importInProgress"
            @update:model-value="() => void importExistingPreset()"
          />
        </UFormField>

        <UFormField
          class="min-w-0"
          :label="t('common.importString')"
          :help="t('common.importStringDesc')"
        >
          <UFieldGroup size="lg" class="w-full">
            <UInput
              id="import_string"
              dir="ltr"
              v-model="importString"
              type="text"
              autocomplete="off"
              class="w-full min-w-0 flex-1"
              :disabled="importInProgress"
              @keydown.enter.prevent="() => void importItem()"
            />

            <UButton
              type="button"
              color="neutral"
              variant="outline"
              icon="i-lucide-import"
              :loading="importInProgress"
              :disabled="!importString || importInProgress"
              class="justify-center"
              @click="() => void importItem()"
            >
              {{ t('common.import') }}
            </UButton>
          </UFieldGroup>
        </UFormField>
      </div>
    </details>

    <div v-if="pendingActions.length" class="ytp-card-padded-lg space-y-3">
      <div class="space-y-1">
        <div class="flex items-center gap-2 text-sm font-semibold text-highlighted">
          <UIcon name="i-lucide-list-ordered" class="size-4 text-toned" />
          <span>{{ t('presets.importActions') }}</span>
        </div>
        <p class="text-xs text-toned">{{ t('presets.importActionsDesc') }}</p>
      </div>
      <UAlert v-if="importToolsError" color="error" variant="soft" :title="importToolsError" />
      <div
        v-for="row in pendingActions"
        :key="row.id"
        class="ytp-form-group grid gap-2 p-3 sm:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]"
      >
        <p class="self-center font-mono text-xs text-toned" dir="ltr">
          {{ t('presets.importActionRef', { ref: row.ref }) }}
        </p>
        <div class="flex items-center gap-2">
          <USelectMenu
            v-model="row.tool"
            :items="importToolItems"
            value-key="value"
            label-key="label"
            :placeholder="t('common.selectOption')"
            :aria-label="`${t('common.selectOption')}: ${row.ref}`"
            :search-input="{ placeholder: t('common.search') }"
            :disabled="importInProgress"
            size="lg"
            class="w-full min-w-0"
          />
          <UTooltip
            v-if="row.options && Object.keys(row.options).length"
            :text="t('presets.useToolDefault')"
          >
            <UButton
              type="button"
              color="neutral"
              variant="outline"
              icon="i-lucide-rotate-ccw"
              square
              :aria-label="t('presets.useToolDefault')"
              :disabled="importInProgress"
              @click="row.options = undefined"
            />
          </UTooltip>
        </div>
      </div>
      <div class="flex justify-end">
        <UButton
          type="button"
          color="primary"
          icon="i-lucide-check"
          :disabled="!pendingResolved || importInProgress"
          @click="applyPendingActions"
        >
          {{ t('common.apply') }}
        </UButton>
      </div>
    </div>

    <div class="ytp-card-padded-lg space-y-4">
      <UFormField class="w-full" :label="t('common.name')" :help="t('common.presetNameDesc')">
        <UInput
          id="name"
          v-model="form.name"
          type="text"
          size="lg"
          :disabled="addInProgress"
          class="w-full"
          @update:model-value="normalizeName"
        />
      </UFormField>

      <UFormField class="w-full" :label="t('common.description')">
        <UTextarea
          id="description"
          v-model="form.description"
          :disabled="addInProgress"
          :placeholder="t('common.extrasInstructions')"
          :rows="3"
          size="lg"
          variant="outline"
          color="neutral"
          class="w-full"
        />
      </UFormField>
    </div>

    <div class="ytp-card-padded-lg grid gap-4 sm:grid-cols-2">
      <UFormField
        class="w-full"
        :label="t('common.priority')"
        :help="t('common.presetPriorityDesc')"
      >
        <UInput
          id="priority"
          v-model.number="form.priority"
          type="number"
          min="0"
          placeholder="0"
          size="lg"
          :disabled="addInProgress"
          class="w-full"
        />
      </UFormField>

      <UFormField
        class="w-full"
        :label="t('presets.maxWorkers')"
        :help="t('presets.maxWorkersDesc')"
      >
        <UInput
          id="max_workers"
          v-model.number.optional="form.max_workers"
          type="number"
          min="0"
          :max="MAX_PRESET_WORKERS"
          step="1"
          placeholder="0"
          size="lg"
          :disabled="addInProgress"
          class="w-full"
        />
      </UFormField>
    </div>

    <div class="ytp-card-padded-lg space-y-4">
      <UFormField
        class="w-full"
        :label="t('common.downloadPath')"
        :description="t('common.presetPathDesc')"
      >
        <FolderInput
          id="folder"
          v-model="form.folder"
          :base-path="config.app.download_path"
          :placeholder="t('common.leaveEmptyDefault')"
          :disabled="addInProgress"
        />
      </UFormField>

      <UFormField
        class="w-full"
        :label="t('common.outputTemplate')"
        :description="t('common.presetTemplateDesc')"
      >
        <UInput
          id="output_template"
          dir="ltr"
          v-model="form.template"
          type="text"
          :placeholder="t('common.leaveEmptyDefaultTemplate')"
          size="lg"
          :disabled="addInProgress"
          class="w-full"
        />
      </UFormField>
    </div>

    <div class="ytp-card-padded-lg">
      <UFormField class="w-full" :ui="editorFieldUi" :label="t('common.cliOptions')">
        <template #hint>
          <button
            type="button"
            class="font-medium text-primary hover:underline"
            @click="showOptions = true"
          >
            {{ t('common.cliOptionsViewAll') }}
          </button>
        </template>
        <template #description>
          <a
            target="_blank"
            class="text-primary hover:underline"
            href="https://github.com/arabcoders/ytptube/blob/master/app/features/ytdlp/utils.py#L29"
          >
            {{ t('common.cliOptionsDescIgnored') }}
          </a>
        </template>
        <TextareaAutocomplete
          id="cli_options"
          v-model="form.cli"
          :options="ytDlpOpt"
          :disabled="addInProgress"
        />
      </UFormField>
    </div>

    <div class="ytp-card-padded-lg">
      <div class="flex flex-wrap items-center justify-between gap-x-3 gap-y-1">
        <button
          type="button"
          class="inline-flex items-center gap-1.5 text-sm font-semibold text-highlighted"
          :aria-expanded="showCookies"
          :aria-controls="cookiesPanelId"
          @click="showCookies = !showCookies"
        >
          <UIcon
            name="i-lucide-chevron-down"
            class="size-4 text-toned"
            :class="{ 'rotate-180': showCookies }"
            aria-hidden="true"
          />
          {{ t('common.cookiesLabel') }}
        </button>

        <div
          class="ms-auto flex flex-wrap justify-end gap-x-3 gap-y-1"
          role="group"
          :aria-label="t('common.cookiesLabel')"
        >
          <button
            type="button"
            class="text-sm font-medium text-toned hover:text-highlighted hover:underline disabled:opacity-50"
            :disabled="addInProgress || !form.cookies"
            @click="form.cookies = ''"
          >
            {{ t('common.clear') }}
          </button>
          <button
            type="button"
            class="text-sm font-medium text-primary hover:underline disabled:opacity-50"
            :disabled="addInProgress"
            @click="triggerCookieUpload"
          >
            {{ t('common.uploadFile') }}
          </button>
        </div>
      </div>

      <UFormField
        v-show="showCookies"
        :id="cookiesPanelId"
        class="mt-2 w-full"
        :ui="{ ...editorFieldUi, label: 'sr-only' }"
        :label="t('common.cookiesLabel')"
      >
        <template #description>
          <span class="text-sm text-toned">
            {{ t('common.cookiesDesc') }}
            <NuxtLink
              target="_blank"
              to="https://github.com/yt-dlp/yt-dlp/wiki/FAQ#how-do-i-pass-cookies-to-yt-dlp"
              class="text-sm text-primary hover:underline"
              >{{ t('common.recommendedAddon') }}</NuxtLink
            >
          </span>
        </template>
        <TextDropzone
          ref="cookiesDropzoneRef"
          id="cookies"
          :rows="7"
          v-model="form.cookies"
          :disabled="addInProgress"
          dir="ltr"
          @error="showActionError"
          :placeholder="t('common.cookiesPlaceholder')"
        />
      </UFormField>
    </div>

    <div class="ytp-card-padded-lg">
      <PresetActions
        v-model="afterDownload"
        :disabled="addInProgress || importInProgress || pendingActions.length > 0"
      />
    </div>

    <UModal
      v-if="showOptions"
      v-model:open="showOptions"
      :title="t('common.cliOptions')"
      :dismissible="true"
      :ui="{ content: 'sm:max-w-6xl', body: 'p-0' }"
    >
      <template #description>
        <span class="sr-only">{{ t('common.browseYtdlpFlags') }}</span>
      </template>

      <template #body>
        <YTDLPOptions />
      </template>
    </UModal>
  </form>
</template>

<script setup lang="ts">
import PresetActions from '~/components/PresetActions.vue';
import TextareaAutocomplete from '~/components/TextareaAutocomplete.vue';
import TextDropzone from '~/components/TextDropzone.vue';
import type { ImportedItem } from '~/types';
import type { AutoCompleteOptions } from '~/types/autocomplete';
import type { Preset, PresetAction } from '~/types/presets';
import { normalizePresetName } from '~/utils';
import {
  isPresetWorkerLimit,
  MAX_PRESET_WORKERS,
  normalizePresetActions,
  parsePresetActions,
  type PresetActionImport,
} from '~/utils/presets';

const { t } = useI18n();

const emitter = defineEmits<{
  (event: 'dirty-change' | 'valid-change', value: boolean): void;
  (event: 'submit', payload: { reference: number | null; preset: Preset }): void;
}>();

const props = defineProps<{
  reference?: number | null;
  preset: Partial<Preset>;
  addInProgress?: boolean;
}>();

const SKIP_ACTION = 'skip';

type PendingAction = Omit<PresetActionImport, 'tool'> & {
  id: number;
  tool?: number | typeof SKIP_ACTION;
};

const config = useYtpConfig();
const dialog = useDialog();
const { presets, findPreset, selectItems } = usePresetOptions();
const { tools, loadTools, toolsError: importToolsError } = useToolbox();
const action = useFormSubmit();

const form = reactive<Omit<Preset, 'max_workers'> & { max_workers?: number }>({
  name: '',
  description: '',
  folder: '',
  template: '',
  cookies: '',
  cli: '',
  default: false,
  priority: 0,
  actions: {},
  ...JSON.parse(JSON.stringify(props.preset || {})),
  max_workers: props.preset.max_workers ?? 0,
});
const maxWorkers = computed(() => form.max_workers ?? 0);
const afterDownload = computed<PresetAction[]>({
  get: () => form.actions?.after_download ?? [],
  set: (value) => {
    form.actions = { ...(form.actions ?? {}), after_download: value };
  },
});

const importString = ref('');
const selectedPreset = ref<string>('');
const importInProgress = ref(false);
const pendingActions = ref<PendingAction[]>([]);
const showOptions = ref(false);
const showCookies = ref(Boolean(props.preset.cookies));
const cookiesPanelId = useId();
const ytDlpOpt = ref<AutoCompleteOptions>([]);
const cookiesDropzoneRef = ref<InstanceType<typeof TextDropzone> | null>(null);
let nextPendingAction = 1;

const editorFieldUi = {
  container: 'flex flex-col',
};

const importPresetItems = computed(() => selectItems.value);
const importToolItems = computed(() => [
  ...tools.value.map(({ id, name }) => ({ value: id, label: name })),
  { value: SKIP_ACTION, label: t('presets.skipAction') },
]);
const toActions = (rows: readonly PendingAction[]) =>
  normalizePresetActions({
    after_download: rows.flatMap(({ tool, options }) =>
      typeof tool === 'number' ? [{ tool, options }] : [],
    ),
  });
const pendingResolved = computed(
  () =>
    pendingActions.value.length > 0 && pendingActions.value.every(({ tool }) => tool !== undefined),
);
const applyPendingActions = (): void => {
  if (!pendingResolved.value) return;
  form.actions = toActions(pendingActions.value);
  pendingActions.value = [];
};

const dirtySource = computed(() => ({
  reference: props.reference ?? null,
  form: JSON.parse(JSON.stringify({ ...form, max_workers: maxWorkers.value })),
  importString: importString.value,
  selectedPreset: selectedPreset.value,
  pendingActions: JSON.parse(JSON.stringify(pendingActions.value)),
}));
const { isDirty, markClean } = useDirtyState(dirtySource);

watch(
  () => props.preset,
  (value) => {
    Object.assign(form, {
      name: '',
      description: '',
      folder: '',
      template: '',
      cookies: '',
      cli: '',
      default: false,
      priority: 0,
      actions: {},
      ...JSON.parse(JSON.stringify(value || {})),
      max_workers: value.max_workers ?? 0,
    });

    importString.value = '';
    selectedPreset.value = '';
    pendingActions.value = [];
    action.clear();
    nextTick(() => {
      markClean();
      emitter('dirty-change', false);
    });
  },
  { deep: true },
);

watch(isDirty, (value: boolean) => emitter('dirty-change', value));

watch(
  () => config.ytdlp_options,
  (newOptions) =>
    (ytDlpOpt.value = newOptions
      .filter((opt) => !opt.ignored)
      .flatMap((opt) =>
        opt.flags
          .filter((flag) => flag.startsWith('--'))
          .map((flag) => ({ value: flag, description: opt.description || '' })),
      )),
  { immediate: true },
);

const triggerCookieUpload = (): void => {
  showCookies.value = true;
  cookiesDropzoneRef.value?.triggerFileSelect();
};

const showActionError = (message: string): void => {
  action.setError(new Error(message));
};

const hasFormContent = computed(() => {
  return Boolean(
    form.name ||
    form.cli ||
    form.template ||
    form.folder ||
    form.cookies ||
    form.description ||
    form.priority !== 0 ||
    maxWorkers.value !== 0 ||
    Boolean(form.actions?.after_download?.length) ||
    pendingActions.value.length > 0,
  );
});

const normalizeName = (value: string): void => {
  form.name = normalizePresetName(value);
};

const maxWorkersError = computed(() =>
  t('common.validationIntegerRange', {
    field: t('presets.maxWorkers'),
    min: 0,
    max: MAX_PRESET_WORKERS,
  }),
);

const formError = computed(() => {
  if (!String(form.name).trim() || !normalizePresetName(String(form.name))) {
    return t('common.validationNameRequired');
  }

  if (pendingActions.value.length && !pendingResolved.value) {
    return t('presets.resolveActions');
  }

  if (
    presets.value.some(
      (item) => item.id !== props.reference && item.name === normalizePresetName(String(form.name)),
    )
  ) {
    return t('common.presetNameAlreadyInUse');
  }

  if (!Number.isInteger(form.priority) || form.priority < 0) {
    return t('common.validationNonNegativeInteger', { field: t('common.priority') });
  }

  if (!isPresetWorkerLimit(maxWorkers.value)) {
    return maxWorkersError.value;
  }

  return '';
});
const canSubmit = computed(() => !formError.value && !importInProgress.value);
watch(canSubmit, (value) => emitter('valid-change', value), { immediate: true });

const confirmImportOverwrite = async (): Promise<boolean> => {
  if (!hasFormContent.value) {
    return true;
  }

  const { status } = await dialog.confirmDialog({
    title: t('common.overwriteForm'),
    message: t('common.overwriteFormDesc'),
    confirmText: t('common.overwrite'),
    cancelText: t('common.cancel'),
    confirmColor: 'warning',
  });

  return status === true;
};

const convertOptions = async (args: string): Promise<Record<string, any> | null> => {
  action.clear();
  try {
    const response = await convertCliOptions(args);

    if (response.output_template) {
      form.template = response.output_template;
    }

    if (response.download_path) {
      form.folder = response.download_path;
    }

    return response.opts as Record<string, any>;
  } catch (error) {
    showActionError(error instanceof Error ? error.message : t('common.unknownError'));
    return null;
  }
};

const checkInfo = async (): Promise<void> => {
  if (!canSubmit.value) {
    return;
  }
  action.clear();

  if (pendingActions.value.length) {
    applyPendingActions();
  }

  const normalizedName = normalizePresetName(String(form.name));
  form.name = normalizedName;

  if (form.folder) {
    form.folder = form.folder.trim();
    await nextTick();
  }

  if (form.cli && '' !== form.cli) {
    const options = await convertOptions(form.cli);
    if (null === options) {
      return;
    }
    form.cli = form.cli.trim();
  }

  const copy: Preset = JSON.parse(
    JSON.stringify({
      ...form,
      max_workers: maxWorkers.value,
      actions: normalizePresetActions(form.actions),
    }),
  );
  for (const key in copy) {
    const value = copy[key as keyof Preset];
    if (typeof value === 'string') {
      (copy as any)[key] = value.trim();
    }
  }

  emitter('submit', { reference: toRaw(props.reference ?? null), preset: toRaw(copy) });
};

const importItem = async (): Promise<void> => {
  if (importInProgress.value) {
    return;
  }

  action.clear();
  const value = importString.value.trim();
  if (!value) {
    showActionError(t('common.validationImportRequired'));
    return;
  }

  importInProgress.value = true;
  try {
    if (!(await confirmImportOverwrite())) {
      return;
    }

    const item = decode(value) as Partial<Preset> & ImportedItem;

    if (!item?._type || 'preset' !== item._type) {
      showActionError(
        t('common.validationInvalidImport', {
          expected: 'preset',
          type: item?._type ?? 'unknown',
        }),
      );
      return;
    }

    if (item.max_workers !== undefined && !isPresetWorkerLimit(item.max_workers)) {
      showActionError(maxWorkersError.value);
      return;
    }

    let importedActions: PresetActionImport[] | null = null;
    if (item.actions !== undefined) {
      await loadTools();
      importedActions = parsePresetActions(item.actions, item._version, tools.value);
      if (importedActions === null) {
        showActionError(t('errors.INVALID', { field: t('common.actions') }));
        return;
      }
    }

    if (item.name) {
      form.name = normalizePresetName(item.name);
    }
    if (item.cli) {
      form.cli = item.cli;
    }
    if (item.template) {
      form.template = item.template;
    }
    if (item.folder) {
      form.folder = item.folder;
    }
    if (item.description) {
      form.description = item.description;
    }
    if (item.priority !== undefined) {
      form.priority = item.priority;
    }
    if (item.max_workers !== undefined) {
      form.max_workers = item.max_workers;
    }

    pendingActions.value = [];
    if (importedActions !== null) {
      const rows: PendingAction[] = importedActions.map((action) => ({
        ...action,
        id: nextPendingAction++,
      }));
      if (rows.some(({ tool }) => tool === undefined)) {
        pendingActions.value = rows;
        form.actions = {};
      } else {
        form.actions = toActions(rows);
      }
    }

    importString.value = '';
    action.clear();
  } catch (error) {
    console.error(error);
    showActionError(
      t('common.validationImportParseFailed', {
        error: error instanceof Error ? error.message : t('common.unknownError'),
      }),
    );
  } finally {
    importInProgress.value = false;
  }
};

const importExistingPreset = async (): Promise<void> => {
  if (importInProgress.value) {
    return;
  }

  action.clear();
  if (!selectedPreset.value) {
    return;
  }

  importInProgress.value = true;
  try {
    if (!(await confirmImportOverwrite())) {
      selectedPreset.value = '';
      return;
    }

    const preset = findPreset(selectedPreset.value);
    if (!preset) {
      showActionError(t('common.presetNotFoundShort'));
      return;
    }

    form.cli = preset.cli || '';
    form.folder = preset.folder || '';
    form.template = preset.template || '';
    form.cookies = preset.cookies || '';
    form.description = preset.description || '';
    form.priority = preset.priority ?? 0;
    form.max_workers = preset.max_workers ?? 0;
    form.actions = JSON.parse(JSON.stringify(preset.actions ?? {}));
    pendingActions.value = [];

    await nextTick();
    selectedPreset.value = '';
    action.clear();
  } finally {
    importInProgress.value = false;
  }
};

onMounted(() => {
  markClean();
  emitter('dirty-change', false);
});
</script>
