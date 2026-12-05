<template>
  <div ref="root" class="space-y-4">
    <h3 class="text-sm font-semibold text-highlighted">{{ t('common.actions') }}</h3>

    <div class="flex flex-wrap items-start justify-between gap-2">
      <div class="min-w-0 space-y-1">
        <h4 class="text-sm font-semibold text-highlighted">{{ t('presets.afterDownload') }}</h4>
        <p class="text-xs text-toned">{{ t('presets.afterDownloadDesc') }}</p>
      </div>

      <UButton
        type="button"
        color="neutral"
        variant="outline"
        size="sm"
        icon="i-lucide-plus"
        :disabled="disabled || !canAdd"
        @click="addRow"
      >
        {{ t('common.add') }}
      </UButton>
    </div>

    <UAlert v-if="toolsError" color="error" variant="soft" :title="toolsError" />
    <p v-else-if="isToolsLoading" role="status" class="text-sm text-toned">
      {{ t('common.loading') }}
    </p>

    <ol v-if="rows.length" role="list" class="space-y-3">
      <li
        v-for="(row, index) in rows"
        :key="row.id"
        :data-action-id="row.id"
        class="ytp-form-group space-y-3 p-3 transition"
        :class="{
          'opacity-50': row.id === draggedId,
          'ring-2 ring-primary': row.id === dropTargetId && row.id !== draggedId,
        }"
      >
        <div class="flex items-start gap-2">
          <UTooltip :text="t('presets.reorderHint')">
            <button
              type="button"
              class="flex size-8 shrink-0 cursor-grab touch-none items-center justify-center rounded-md bg-elevated text-toned hover:text-primary focus-visible:outline-2 focus-visible:outline-primary active:cursor-grabbing disabled:cursor-not-allowed disabled:opacity-50"
              :aria-label="t('presets.reorderAction', { position: index + 1 })"
              :data-action-grip="row.id"
              :disabled="disabled"
              @pointerdown="startDrag($event, row.id)"
              @pointermove="dragRow"
              @pointerup="dropRow"
              @pointercancel="endDrag"
              @keydown.up.prevent="moveByKeyboard($event, row.id, -1)"
              @keydown.down.prevent="moveByKeyboard($event, row.id, 1)"
            >
              <UIcon name="i-lucide-grip-vertical" class="size-5" />
            </button>
          </UTooltip>

          <div class="min-w-0 flex-1 space-y-3">
            <div class="flex flex-wrap items-center justify-between gap-2">
              <span class="text-xs font-medium text-muted">
                {{ index + 1 }}
              </span>

              <UButton
                type="button"
                color="neutral"
                variant="outline"
                size="sm"
                icon="i-lucide-trash"
                :aria-label="t('common.remove')"
                :disabled="disabled"
                @click="removeRow(row.id)"
              />
            </div>

            <UFormField :label="t('common.operation')">
              <USelectMenu
                :model-value="row.tool"
                :items="toolItems(row)"
                value-key="id"
                label-key="name"
                :search-input="{ placeholder: t('common.search') }"
                :disabled="disabled"
                size="lg"
                class="w-full"
                @update:model-value="setTool(row, $event)"
              />
            </UFormField>

            <UAlert
              v-if="toolWarning(row)"
              color="warning"
              variant="soft"
              :title="toolWarning(row)"
            />

            <div v-if="fieldsFor(row).length" class="grid gap-3 sm:grid-cols-2">
              <div v-for="field in fieldsFor(row)" :key="field.name" class="min-w-0 space-y-1">
                <DLInput
                  :id="`preset-action-${row.id}-${field.name}`"
                  :model-value="optionValue(row, field)"
                  :type="field.type"
                  :label="field.label"
                  :description="field.description"
                  :nullable="field.nullable"
                  :min="field.min"
                  :max="field.max"
                  :step="field.step"
                  :items="field.items"
                  :disabled="disabled"
                  @update:model-value="setOption(row, field, $event)"
                />

                <div v-if="hasOption(row, field)" class="flex justify-end">
                  <UButton
                    type="button"
                    color="neutral"
                    variant="ghost"
                    size="xs"
                    icon="i-lucide-rotate-ccw"
                    :disabled="disabled"
                    @click="resetOption(row, field)"
                  >
                    {{ t('presets.useToolDefault') }}
                  </UButton>
                </div>
              </div>
            </div>

            <div v-if="optionWarning(row)" class="flex flex-wrap items-center gap-2">
              <UAlert
                class="min-w-0 flex-1"
                color="warning"
                variant="soft"
                :title="optionWarning(row)"
              />
              <UButton
                type="button"
                color="neutral"
                variant="outline"
                size="sm"
                icon="i-lucide-rotate-ccw"
                :disabled="disabled"
                @click="resetOptions(row)"
              >
                {{ t('presets.useToolDefault') }}
              </UButton>
            </div>
          </div>
        </div>
      </li>
    </ol>
  </div>
</template>

<script setup lang="ts">
import DLInput from '~/components/DLInput.vue';
import { useToolbox } from '~/composables/useToolbox';
import type { PresetAction, PresetActionOptions } from '~/types/presets';
import type { ToolboxOptionField, ToolboxOptionValue } from '~/types/toolbox';
import { movePresetAction } from '~/utils/presets';
import { toolboxOptionDefaults, toolboxOptionFields } from '~/utils/toolbox';

type ActionRow = {
  id: number;
  tool: number;
  options: PresetActionOptions;
};

type ToolChoice = {
  id: number;
  name: string;
};

const props = defineProps<{ disabled?: boolean }>();
const actions = defineModel<PresetAction[]>({ default: () => [] });

const { t } = useI18n();
const { tools, isToolsLoading, toolsError, loadTools } = useToolbox();

const root = ref<HTMLElement | null>(null);
const rows = ref<ActionRow[]>([]);
const toolsReady = ref(false);
const draggedId = ref<number | null>(null);
const dropTargetId = ref<number | null>(null);
let nextId = 1;

const toPayload = (items: readonly ActionRow[]): PresetAction[] =>
  items.map(({ tool, options }) => ({
    tool,
    ...(Object.keys(options).length ? { options: { ...options } } : {}),
  }));

const fromActions = (items: readonly PresetAction[]): ActionRow[] =>
  items.map((action) => ({
    id: nextId++,
    tool: action.tool,
    options: { ...(action.options ?? {}) },
  }));

watch(
  actions,
  (value) => {
    if (JSON.stringify(value ?? []) === JSON.stringify(toPayload(rows.value))) return;
    rows.value = fromActions(value ?? []);
  },
  { deep: true, immediate: true },
);

watch(
  rows,
  () => {
    const value = toPayload(rows.value);
    if (JSON.stringify(value) === JSON.stringify(actions.value ?? [])) return;
    actions.value = value;
  },
  { deep: true },
);

const toolFor = (id: number) => tools.value.find((item) => item.id === id);

const toolChoices = computed<ToolChoice[]>(() => tools.value.map(({ id, name }) => ({ id, name })));

const toolItems = (row: ActionRow): ToolChoice[] => {
  if (!toolsReady.value || toolFor(row.tool)) return toolChoices.value;

  return [...toolChoices.value, { id: row.tool, name: t('presets.missingTool', { id: row.tool }) }];
};

const canAdd = computed(() => tools.value.length > 0);

const fieldsFor = (row: ActionRow): ToolboxOptionField[] =>
  toolboxOptionFields(toolFor(row.tool)?.options_schema ?? {}).fields;

const toolWarning = (row: ActionRow): string => {
  const item = toolFor(row.tool);
  return item && !item.available ? item.reason || t('presets.toolUnavailable') : '';
};

const optionWarning = (row: ActionRow): string => {
  const item = toolFor(row.tool);
  if (!item) return '';

  const schema = toolboxOptionFields(item.options_schema);
  const declared = new Set([...schema.fields.map((field) => field.name), ...schema.unsupported]);
  const unknown = Object.keys(row.options).filter((name) => !declared.has(name));
  const fields = [...schema.unsupported, ...unknown];

  return fields.length ? t('toolbox.unsupportedOptions', { fields: fields.join(', ') }) : '';
};

const defaultFor = (field: ToolboxOptionField): ToolboxOptionValue | undefined =>
  toolboxOptionDefaults([field])[field.name];

const hasOption = (row: ActionRow, field: ToolboxOptionField): boolean =>
  Object.prototype.hasOwnProperty.call(row.options, field.name);

const optionValue = (row: ActionRow, field: ToolboxOptionField): ToolboxOptionValue | undefined =>
  hasOption(row, field) ? row.options[field.name] : defaultFor(field);

const setOption = (
  row: ActionRow,
  field: ToolboxOptionField,
  value: string | number | boolean | null | undefined,
): void => {
  if (value === null || value === undefined) {
    Reflect.deleteProperty(row.options, field.name);
    return;
  }

  row.options[field.name] = value;
};

const resetOption = (row: ActionRow, field: ToolboxOptionField): void => {
  Reflect.deleteProperty(row.options, field.name);
};

const resetOptions = (row: ActionRow): void => {
  row.options = {};
};

const setTool = (row: ActionRow, value: unknown): void => {
  if (typeof value !== 'number' || value === row.tool) return;
  row.tool = value;
  row.options = {};
};

const addRow = (): void => {
  if (props.disabled) return;

  const tool = tools.value.find((item) => item.available) ?? tools.value[0];
  if (!tool) return;

  rows.value = [...rows.value, { id: nextId++, tool: tool.id, options: {} }];
};

const removeRow = (id: number): void => {
  rows.value = rows.value.filter((row) => row.id !== id);
};

const startDrag = (event: PointerEvent, id: number): void => {
  if (props.disabled || event.button !== 0 || !(event.currentTarget instanceof HTMLElement)) {
    return;
  }

  event.currentTarget.setPointerCapture(event.pointerId);
  draggedId.value = id;
  dropTargetId.value = null;
};

const dragRow = (event: PointerEvent): void => {
  if (draggedId.value === null) return;

  const target = document
    .elementFromPoint(event.clientX, event.clientY)
    ?.closest<HTMLElement>('[data-action-id]');
  const id = Number(target?.dataset.actionId);

  dropTargetId.value = Number.isInteger(id) && id !== draggedId.value ? id : null;
};

const endDrag = (): void => {
  draggedId.value = null;
  dropTargetId.value = null;
};

const reorder = (id: number, target: number): void => {
  const from = rows.value.findIndex((row) => row.id === id);
  const to = rows.value.findIndex((row) => row.id === target);
  if (from < 0 || to < 0 || from === to) return;

  rows.value = movePresetAction(rows.value, from, to);
};

const dropRow = (): void => {
  const id = draggedId.value;
  const target = dropTargetId.value;
  endDrag();
  if (id === null || target === null) return;

  reorder(id, target);
};

const moveByKeyboard = async (event: KeyboardEvent, id: number, offset: number): Promise<void> => {
  if (props.disabled) return;

  const from = rows.value.findIndex((row) => row.id === id);
  const to = from + offset;
  if (from < 0 || to < 0 || to >= rows.value.length) return;

  rows.value = movePresetAction(rows.value, from, to);
  await nextTick();
  root.value?.querySelector<HTMLElement>(`[data-action-grip="${id}"]`)?.focus();
};

onMounted(async () => {
  await loadTools();
  toolsReady.value = true;
});
</script>
