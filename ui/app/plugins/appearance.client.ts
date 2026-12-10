import { useStorage } from '@vueuse/core';
import { computed, shallowRef, watch, watchEffect } from 'vue';
import { catalog, defaultTheme, storageKey } from '#build/ytptube-theme-catalog';
import art from '~/assets/brand/kodama-placeholder.svg?raw';

const ids = new Set([defaultTheme, ...catalog.map(({ id }) => id)]);

export default defineNuxtPlugin(() => {
  const saved = useStorage(storageKey, defaultTheme, undefined, { writeDefaults: false });
  const selected = computed(() => (ids.has(saved.value) ? saved.value : defaultTheme));
  const preview = shallowRef<{ owner: symbol; id: string }>();
  const active = computed(() => preview.value?.id ?? selected.value);
  const mode = useColorMode();
  const placeholder = shallowRef('');

  function showPreview(owner: symbol, id?: string) {
    if (id && ids.has(id)) {
      preview.value = { owner, id };
    } else if (preview.value?.owner === owner) {
      preview.value = undefined;
    }
  }

  function select(id: string) {
    if (ids.has(id)) {
      saved.value = id;
    }
  }

  watchEffect(() => {
    const id = active.value;
    if (id === defaultTheme) {
      delete document.documentElement.dataset.ytpTheme;
    } else {
      document.documentElement.dataset.ytpTheme = id;
    }
  });

  // Images and video posters cannot inherit CSS variables from the page.
  watch(
    [active, () => mode.value],
    () => {
      const css = getComputedStyle(document.documentElement);
      const colors = [
        ['--headphones', css.getPropertyValue('--kodama-headphones')],
        ['--glow', css.getPropertyValue('--kodama-glow')],
        ['--panel', css.getPropertyValue('--ui-bg-elevated')],
      ]
        .filter(([, color]) => color)
        .map(([role, color]) => `${role}:${color}`)
        .join(';');
      const svg = art.replace('<!-- palette -->', `<style>:root{${colors}}</style>`);
      placeholder.value = `data:image/svg+xml,${encodeURIComponent(svg)}`;
    },
    { immediate: true, flush: 'post' },
  );

  return { provide: { appearance: { selected, select, showPreview, placeholder } } };
});
