<template>
  <div class="min-w-0 space-y-1">
    <dt class="flex items-center gap-1.5 text-xs text-muted">
      <UIcon name="i-lucide-repeat" class="size-3.5 shrink-0" />
      {{ t('retries.attempts') }}
    </dt>
    <dd>{{ attempts ?? defaults?.attempts }}</dd>
  </div>

  <div class="min-w-0 space-y-1">
    <dt class="flex items-center gap-1.5 text-xs text-muted">
      <UIcon name="i-lucide-clock" class="size-3.5 shrink-0" />
      {{ t('retries.delay') }}
    </dt>
    <dd>
      <bdi :dir="delays.length ? 'ltr' : 'auto'">{{
        delays.length ? delayLabel(delays, t) : defaults?.delay
      }}</bdi>
    </dd>
  </div>

  <div class="min-w-0 space-y-1">
    <dt class="flex items-center gap-1.5 text-xs text-muted">
      <UIcon name="i-lucide-rotate-ccw" class="size-3.5 shrink-0" />
      {{ preview ? t('retries.freshAttempt') : t('retries.fresh') }}
    </dt>
    <dd>
      {{ fresh === null ? defaults?.fresh : fresh ? t('common.yesLabel') : t('common.noLabel') }}
    </dd>
  </div>
</template>

<script setup lang="ts">
import type { RetryLabels } from '~/types/retries';
import { delayLabel } from '~/utils/retries';

defineProps<{
  attempts: number | null;
  delays: number[];
  fresh: boolean | null;
  defaults?: RetryLabels;
  preview?: boolean;
}>();
const { t } = useI18n();
</script>
