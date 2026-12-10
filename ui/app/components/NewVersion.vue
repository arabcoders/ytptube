<template>
  <div
    v-if="available"
    class="ytp-card space-y-2 border-success/35 bg-success/10 px-3 py-2.5 sm:px-4"
  >
    <div class="flex flex-wrap items-center gap-x-4 gap-y-3">
      <div class="flex min-w-0 items-center gap-3" role="status">
        <span
          class="ytp-detail-icon border-success/30 bg-success/15 text-success"
          aria-hidden="true"
        >
          <UIcon name="i-lucide-circle-check-big" class="size-4" />
        </span>
        <p class="text-sm font-medium text-highlighted">
          {{ t(downloading ? 'common.downloading' : 'app.update.newVersionInstalled') }}
        </p>
      </div>

      <div class="ms-auto flex max-w-full flex-wrap justify-end gap-2">
        <UButton
          v-if="showChangelog"
          to="/changelog"
          color="neutral"
          variant="ghost"
          size="sm"
          :label="t('app.update.viewChangelog')"
        />
        <UButton
          icon="i-lucide-refresh-cw"
          size="sm"
          :label="t(failed ? 'common.retryDownload' : 'app.update.reloadApp')"
          :loading="downloading"
          @click="reload"
        />
      </div>
    </div>
    <p v-if="failed" class="text-sm text-error" role="alert">
      {{ t('common.requestFailed') }}
    </p>
  </div>
</template>

<script setup lang="ts">
import { useDocumentVisibility, useEventListener, useIntervalFn } from '@vueuse/core';
import { onMounted, onScopeDispose, ref, watch } from 'vue';
import { fetchBuildId, warmBuild } from '~/utils/buildUpdate';

defineProps<{ showChangelog?: boolean }>();

const { t } = useI18n();
const { app } = useRuntimeConfig();
const visibility = useDocumentVisibility();
const available = ref(false);
const downloading = ref(false);
const failed = ref(false);
let checker: AbortController | undefined;
let download: AbortController | undefined;
let disposed = false;

function assetDirectory() {
  const base = new URL(app.baseURL, location.origin);
  const assets = app.buildAssetsDir.replace(/^\/+|\/+$/g, '');
  return new URL(`${assets}/`, base);
}

async function checkForUpdate() {
  if (
    import.meta.dev ||
    disposed ||
    checker ||
    downloading.value ||
    visibility.value !== 'visible'
  ) {
    return;
  }

  const controller = new AbortController();
  checker = controller;
  const timeout = setTimeout(() => controller.abort(), 5000);
  try {
    const build = await fetchBuildId(assetDirectory(), controller.signal);
    if (!controller.signal.aborted) {
      available.value = build !== app.buildId;
      if (!available.value) {
        failed.value = false;
      }
    }
  } catch {
    // A failed check does not tell us whether an update is available.
  } finally {
    clearTimeout(timeout);
    checker = undefined;
  }
}

async function reload() {
  if (downloading.value) {
    return;
  }

  checker?.abort();
  downloading.value = true;
  failed.value = false;
  const controller = new AbortController();
  download = controller;
  const { signal } = controller;
  const timeout = setTimeout(() => controller.abort(), 15_000);
  const page = new URL(location.href);
  page.hash = '';
  const directory = assetDirectory();

  try {
    const build = await fetchBuildId(directory, signal);
    if (build === app.buildId) {
      available.value = false;
      return;
    }

    await warmBuild(page, directory, build, signal);
    if (
      (await fetchBuildId(directory, signal)) !== build ||
      location.href.split('#')[0] !== page.href
    ) {
      throw new Error('The page or build changed during the download.');
    }
    if (!signal.aborted) {
      location.reload();
    }
  } catch {
    if (!disposed) {
      failed.value = true;
    }
  } finally {
    clearTimeout(timeout);
    controller.abort();
    download = undefined;
    downloading.value = false;
  }
}

onMounted(checkForUpdate);
useIntervalFn(checkForUpdate, 60_000);
useEventListener('online', checkForUpdate);
watch(visibility, checkForUpdate);
onScopeDispose(() => {
  disposed = true;
  checker?.abort();
  download?.abort();
});
</script>
