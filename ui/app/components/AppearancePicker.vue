<template>
  <UFormField :label="t('app.theme.colorMode')" :ui="fieldUi">
    <USelect v-model="color.preference" :items="modes" size="md" class="w-full" />
  </UFormField>

  <UFormField :label="t('app.settings.theme')" :ui="fieldUi">
    <USelectMenu
      v-model:open="open"
      :model-value="selected"
      :items="themes"
      value-key="id"
      highlight-on-hover
      size="md"
      class="w-full"
      @highlight="showPreview(owner, open ? $event?.value : undefined)"
      @update:open="(value) => !value && showPreview(owner)"
      @update:model-value="choose"
    >
      <template #item-leading="{ item }">
        <span
          :data-ytp-theme="item.id === defaultTheme ? undefined : item.id"
          class="ytp-theme-swatch"
          aria-hidden="true"
        >
          <span class="size-2 rounded-full bg-(--swatch-text)" />
          <span class="size-2 rounded-full bg-(--swatch-accent)" />
        </span>
      </template>
    </USelectMenu>
  </UFormField>
</template>

<script setup lang="ts">
import { computed, onScopeDispose, ref } from 'vue';
import { catalog, defaultTheme } from '#build/ytptube-theme-catalog';

defineProps<{ fieldUi?: { root: string; container: string } }>();

const { t } = useI18n();
const color = useColorMode();
const { selected, select, showPreview } = useNuxtApp().$appearance;
const owner = Symbol();
const open = ref(false);

const modes = computed(() => [
  { label: t('app.theme.system'), value: 'system', icon: 'i-lucide-monitor' },
  { label: t('app.theme.light'), value: 'light', icon: 'i-lucide-sun' },
  { label: t('app.theme.dark'), value: 'dark', icon: 'i-lucide-moon' },
]);
const themes = computed(() => [{ id: defaultTheme, label: t('app.theme.default') }, ...catalog]);

function choose(id: string | undefined) {
  if (id) {
    select(id);
  }
  showPreview(owner);
}

onScopeDispose(() => showPreview(owner));
</script>
