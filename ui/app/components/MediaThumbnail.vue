<template>
  <img :src="source" @error="onError" />
</template>

<script setup lang="ts">
import { computed, ref, watch } from 'vue';

const props = defineProps<{ src?: string; fallback?: string }>();
const { placeholder } = useNuxtApp().$appearance;
const failed = ref<string[]>([]);
const source = computed(
  () =>
    [props.src, props.fallback].find((url) => url && !failed.value.includes(url)) ??
    placeholder.value,
);

watch([() => props.src, () => props.fallback], () => {
  failed.value = [];
});

function onError(event: Event) {
  const image = event.currentTarget;
  if (
    image instanceof HTMLImageElement &&
    image.getAttribute('src') === source.value &&
    source.value !== placeholder.value
  ) {
    failed.value.push(source.value);
  }
}
</script>
