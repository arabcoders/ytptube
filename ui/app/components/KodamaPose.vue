<template>
  <div class="ytp-kodama [&>svg]:h-auto [&>svg]:w-full" aria-hidden="true" v-html="poses[pose]" />
</template>

<script setup lang="ts">
import notFound from '~/assets/brand/kodama-404.svg?raw';
import collecting from '~/assets/brand/kodama-collecting.svg?raw';
import developer from '~/assets/brand/kodama-developer.svg?raw';
import organizing from '~/assets/brand/kodama-organizing.svg?raw';
import scheduling from '~/assets/brand/kodama-scheduling.svg?raw';
import sleeping from '~/assets/brand/kodama-sleeping.svg?raw';

const poses = { collecting, developer, notFound, organizing, scheduling, sleeping };

defineProps<{ pose: keyof typeof poses }>();
</script>
