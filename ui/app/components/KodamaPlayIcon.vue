<template>
  <span class="play-icon ytp-kodama" :class="{ 'embed-icon': embedded }" aria-hidden="true">
    <svg class="size-10" viewBox="17 81 78 84" fill="none">
      <ellipse cx="58" cy="123" rx="33" ry="40" fill="#172B36" />
      <ellipse cx="53" cy="123" rx="27" ry="34" fill="#FF7659" stroke="#172B36" stroke-width="5" />
      <path d="M44 99 Q67 109 66 137" stroke="#DC563F" stroke-width="4" stroke-linecap="round" />
      <path d="M43 110 L63 121.4 L43 132.8 Z" fill="#FFF9E9" stroke-linejoin="round" />
      <path d="M36 106 Q40 97 50 96" stroke="#FFB5A3" stroke-width="3" stroke-linecap="round" />
    </svg>
  </span>
</template>

<script setup lang="ts">
defineProps<{ embedded?: boolean }>();
</script>
