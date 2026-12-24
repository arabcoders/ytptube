<template>
  <div>
    <AppRoot mode="simple" @ready="init" v-slot="{ openSettings }">
      <Shutdown v-if="app_shutdown" />

      <div v-else class="shell-stage shell-surface flex flex-col">
        <div
          class="mx-auto flex min-h-0 w-full max-w-6xl flex-1 flex-col gap-4 px-3 py-4 sm:px-4 sm:py-5"
        >
          <div
            class="ytp-lights-out"
            :class="lightsOut ? 'opacity-100' : 'opacity-0'"
            aria-hidden="true"
          />

          <NewVersion show-changelog />

          <div class="transition-transform duration-300">
            <div class="mx-auto w-full transition-all duration-300" :class="formContainerClass">
              <div class="ytp-card-padded-lg">
                <form autocomplete="off" class="space-y-4" @submit.prevent="addDownload">
                  <FormSubmitError :message="submitError" @dismiss="submitError = ''" />
                  <div class="flex items-start justify-between gap-3">
                    <div class="min-w-0 space-y-1">
                      <div class="flex items-center gap-2 text-base font-semibold text-highlighted">
                        <UIcon name="i-lucide-link" class="size-4 text-toned" />
                        <span>{{ isMobile ? t('simple.mobileTitle') : greetingMessage }}</span>
                      </div>
                    </div>

                    <div class="flex shrink-0 items-center gap-1 sm:gap-2">
                      <UTooltip
                        v-if="socketStore.connectionStatus !== 'connected'"
                        :text="t('common.reconnect')"
                      >
                        <UButton
                          color="neutral"
                          variant="ghost"
                          size="sm"
                          icon="i-lucide-rotate-cw"
                          :loading="socketStore.connectionStatus === 'connecting'"
                          :disabled="socketStore.connectionStatus === 'connecting'"
                          :square="isMobile"
                          @click="socketStore.reconnect"
                        >
                          <span v-if="!isMobile">{{ t('common.reconnect') }}</span>
                        </UButton>
                      </UTooltip>

                      <UDropdownMenu :items="accountMenu(openSettings)" :content="{ align: 'end' }">
                        <UButton
                          color="neutral"
                          variant="ghost"
                          size="sm"
                          icon="i-lucide-user-round"
                          :aria-label="accountLabel"
                          :title="accountLabel"
                          :square="isMobile"
                        >
                          <span v-if="!isMobile">{{ accountLabel }}</span>
                        </UButton>
                      </UDropdownMenu>
                    </div>
                  </div>

                  <div class="flex items-stretch gap-2">
                    <UTooltip
                      :text="showExtras ? t('common.hideOptions') : t('common.showOptions')"
                    >
                      <UButton
                        type="button"
                        color="neutral"
                        :variant="showExtras ? 'soft' : 'outline'"
                        size="lg"
                        :icon="showExtras ? 'i-lucide-chevron-up' : 'i-lucide-chevron-down'"
                        class="shrink-0 justify-center w-12"
                        :disabled="addInProgress"
                        @click="
                          () => {
                            showExtras = !showExtras;
                          }
                        "
                      />
                    </UTooltip>

                    <UFieldGroup size="lg" class="min-w-0 flex-1">
                      <UInput
                        id="download-url"
                        dir="ltr"
                        v-model="formUrl"
                        type="url"
                        :placeholder="t('common.urlPlaceholder')"
                        required
                        :disabled="isFormDisabled"
                        class="min-w-0 flex-1"
                        :ui="{ root: 'w-full' }"
                      />

                      <UButton
                        type="submit"
                        color="primary"
                        icon="i-lucide-download"
                        :loading="addInProgress"
                        :disabled="isFormDisabled || !formUrl.trim()"
                        class="shrink-0 justify-center min-w-20 sm:min-w-28"
                      >
                        {{ t('common.download') }}
                      </UButton>
                    </UFieldGroup>
                  </div>

                  <div v-if="showExtras" class="space-y-3 ytp-border-top-soft pt-4">
                    <UFormField :label="t('common.presetLabel')" class="w-full">
                      <template #label>
                        <span class="inline-flex items-center gap-2 font-semibold">
                          <UIcon name="i-lucide-sliders-horizontal" class="size-4 text-toned" />
                          <span>{{ t('common.presetLabel') }}</span>
                        </span>
                      </template>

                      <USelectMenu
                        id="preset"
                        v-model="formPreset"
                        :items="presetItems"
                        value-key="value"
                        label-key="label"
                        color="neutral"
                        size="lg"
                        class="w-full"
                        :ui="{ content: 'min-w-[13rem]', item: 'ps-6' }"
                        :search-input="{ placeholder: t('common.searchPresets') }"
                        :disabled="isFormDisabled"
                        :placeholder="t('common.selectPreset')"
                      />
                    </UFormField>

                    <div
                      v-if="configStore.dl_fields.length > 0"
                      class="grid gap-3 md:grid-cols-2 xl:grid-cols-3"
                    >
                      <DLInput
                        id="force_download"
                        v-model="dlFields['--no-download-archive']"
                        type="bool"
                        :label="t('common.forceDownload')"
                        icon="i-lucide-download"
                        :disabled="isFormDisabled"
                        compact
                      />

                      <DLInput
                        v-for="(fi, index) in sortedDLFields"
                        :id="fi?.id || `dlf-${index}`"
                        :key="fi.id || `dlf-${index}`"
                        v-model="dlFields[fi.field]"
                        :type="fi.kind"
                        :description="fi.description"
                        :label="fi.name"
                        :icon="fi.icon"
                        :field="fi.field"
                        :disabled="isFormDisabled"
                        compact
                      />
                    </div>
                  </div>
                </form>
              </div>
            </div>
          </div>

          <Transition name="queue-fade">
            <section v-if="showSections" class="w-full space-y-6">
              <section class="space-y-3">
                <div class="flex flex-wrap items-center justify-between gap-3">
                  <button
                    type="button"
                    class="inline-flex items-center gap-2 text-sm font-semibold text-highlighted transition-colors hover:text-default"
                    :aria-expanded="!queueCollapsed"
                    aria-controls="simple-queue-section"
                    @click="queueCollapsed = !queueCollapsed"
                  >
                    <UIcon
                      :name="queueCollapsed ? 'i-lucide-chevron-right' : 'i-lucide-chevron-down'"
                      class="size-3.5 text-toned"
                    />
                    <UIcon name="i-lucide-list-video" class="size-4 text-toned" />
                    <span>{{ queueTitle }}</span>
                  </button>

                  <div
                    v-if="!socketStore.isConnected || stateStore.hasMore()"
                    class="flex flex-wrap items-center gap-2"
                  >
                    <UButton
                      v-if="socketStore.connectionStatus !== 'connected'"
                      color="neutral"
                      variant="outline"
                      size="xs"
                      icon="i-lucide-refresh-cw"
                      :loading="isRefreshing"
                      :disabled="isRefreshing"
                      @click="() => refreshQueue()"
                    >
                      {{ t('common.refresh') }}
                    </UButton>

                    <UButton
                      v-if="stateStore.hasMore()"
                      color="neutral"
                      variant="outline"
                      size="xs"
                      :loading="isRefreshing"
                      @click="() => loadMoreQueue()"
                    >
                      {{ t('common.showMore') }}
                    </UButton>
                  </div>
                </div>

                <Transition name="section-collapse">
                  <div v-if="!queueCollapsed" id="simple-queue-section" class="overflow-hidden">
                    <TransitionGroup
                      v-if="queueItems.length > 0"
                      name="queue-card"
                      tag="div"
                      class="grid grid-cols-1 gap-3 lg:grid-cols-2"
                    >
                      <div
                        v-for="item in queueItems"
                        :key="`queue-${item._id}`"
                        class="ytp-card w-full min-w-0 max-w-full overflow-hidden"
                      >
                        <div class="p-4 pb-0 ytp-border-bottom-soft">
                          <div
                            v-if="downloadingStatuses.has(item.status) || item.status === null"
                            class="queue-progress"
                          >
                            <div
                              class="queue-progress__bar bg-success/35"
                              :style="{ width: progressWidth(item) }"
                            ></div>
                            <div class="queue-progress__label">
                              <template v-if="progressIcon(item)">
                                <UIcon
                                  :name="progressIcon(item)"
                                  :class="[
                                    'me-1 size-4',
                                    ['i-lucide-settings-2', 'i-lucide-loader-circle'].includes(
                                      progressIcon(item),
                                    )
                                      ? 'animate-spin'
                                      : '',
                                  ]"
                                />
                              </template>
                              <span>{{ updateProgress(item) }}</span>
                            </div>
                          </div>
                        </div>

                        <div class="p-4">
                          <div class="flex min-w-0 flex-col gap-4 sm:flex-row">
                            <figure class="ytp-thumbnail relative w-full shrink-0 sm:w-52">
                              <button
                                v-if="item.filename || isEmbedable(item.url)"
                                type="button"
                                class="play-overlay focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-primary"
                                :aria-label="`${t('common.playVideo')}: ${downloadTitle(item)}`"
                                @click="openPlayer(item)"
                              >
                                <KodamaPlayIcon :embedded="!item.filename" />
                                <MediaThumbnail
                                  :src="resolveThumbnail(item)"
                                  :fallback="show_thumbnail ? getRemoteImage(item) : undefined"
                                  alt=""
                                  loading="lazy"
                                  class="aspect-video h-full w-full object-cover"
                                />
                              </button>

                              <MediaThumbnail
                                v-else
                                :src="resolveThumbnail(item)"
                                :fallback="show_thumbnail ? getRemoteImage(item) : undefined"
                                :alt="item.title || t('simple.videoThumbnail')"
                                loading="lazy"
                                class="aspect-video h-full w-full object-cover"
                              />

                              <span
                                v-if="getDurationLabel(item)"
                                class="absolute top-2 right-2 rounded-full bg-black/70 px-2 py-0.5 text-[11px] font-medium text-white"
                              >
                                {{ getDurationLabel(item) }}
                              </span>
                            </figure>

                            <div class="min-w-0 flex-1 space-y-3">
                              <div class="space-y-2">
                                <UTooltip :text="downloadTitleTooltip(item, t('simple.untitled'))">
                                  <a
                                    :href="item.url"
                                    target="_blank"
                                    rel="noreferrer"
                                    class="block truncate text-sm font-semibold text-highlighted hover:underline"
                                  >
                                    <bdi>{{ downloadTitle(item, t('simple.untitled')) }}</bdi>
                                  </a>
                                </UTooltip>

                                <div class="flex flex-wrap items-center gap-2 text-xs">
                                  <span class="inline-flex items-center gap-1.5 text-toned">
                                    <UIcon
                                      :name="getStatusIcon(item)"
                                      :class="[
                                        'size-3.5 shrink-0',
                                        getStatusClass(item),
                                        getStatusIconAnimation(item),
                                      ]"
                                      aria-hidden="true"
                                    />
                                    <span>{{ getStatusLabel(item) }}</span>
                                  </span>

                                  <UBadge
                                    v-if="
                                      item.extras?.retry_attempt && item.extras.retry_attempt > 1
                                    "
                                    color="warning"
                                    variant="soft"
                                    size="sm"
                                    icon="i-lucide-rotate-cw"
                                  >
                                    {{
                                      t('common.retryCount', { count: item.extras.retry_attempt })
                                    }}
                                  </UBadge>

                                  <span
                                    class="inline-flex items-center rounded-full border border-default px-2 py-0.5 text-toned"
                                    :date-datetime="item.datetime"
                                    v-rtime="item.datetime"
                                  />
                                </div>
                              </div>

                              <p class="line-clamp-3 text-xs leading-5 text-toned wrap-break-word">
                                <template v-if="item.error || showMessage(item)">
                                  <template v-if="item.error">
                                    <span class="text-error">{{ item.error }}</span>
                                  </template>
                                  <template v-if="showMessage(item)">
                                    <span class="text-error">{{ item.msg }}</span>
                                  </template>
                                </template>
                                <template v-else>
                                  {{ getDescription(item) || t('simple.noDescription') }}
                                </template>
                              </p>

                              <div
                                class="mt-auto flex flex-wrap items-center justify-end gap-2 pt-1"
                              >
                                <UButton
                                  v-if="!item.status && item.auto_start === false"
                                  color="neutral"
                                  variant="soft"
                                  size="xs"
                                  icon="i-lucide-play-circle"
                                  @click="() => stateStore.startItems([item._id])"
                                >
                                  {{ t('common.start') }}
                                </UButton>

                                <UButton
                                  v-if="!item.status && stateStore.hasActive()"
                                  color="neutral"
                                  variant="soft"
                                  size="xs"
                                  icon="i-lucide-zap"
                                  @click="() => stateStore.forceStartItems([item._id])"
                                >
                                  {{ t('queue.forceStart') }}
                                </UButton>

                                <UButton
                                  v-if="
                                    !item.status &&
                                    stateStore.canPosition(item._id) &&
                                    !stateStore.isFirst(item._id)
                                  "
                                  color="neutral"
                                  variant="soft"
                                  size="xs"
                                  icon="i-lucide-arrow-up-to-line"
                                  @click="() => stateStore.positionItems([item._id], 'front')"
                                >
                                  {{ t('queue.moveToFront') }}
                                </UButton>

                                <UButton
                                  v-if="
                                    !item.status &&
                                    stateStore.canPosition(item._id) &&
                                    !stateStore.isLastPending(item._id)
                                  "
                                  color="neutral"
                                  variant="soft"
                                  size="xs"
                                  icon="i-lucide-arrow-down-to-line"
                                  @click="() => stateStore.positionItems([item._id], 'back')"
                                >
                                  {{ t('queue.moveToBack') }}
                                </UButton>

                                <UButton
                                  v-if="!item.status && item.auto_start === true"
                                  color="neutral"
                                  variant="soft"
                                  size="xs"
                                  icon="i-lucide-pause"
                                  @click="() => stateStore.pauseItems([item._id])"
                                >
                                  {{ t('common.pause') }}
                                </UButton>

                                <UButton
                                  color="neutral"
                                  variant="outline"
                                  size="xs"
                                  icon="i-lucide-x"
                                  @click="() => stateStore.cancelItems([item._id])"
                                >
                                  {{ item.is_live ? t('common.stop') : t('common.cancel') }}
                                </UButton>
                              </div>
                            </div>
                          </div>
                        </div>
                      </div>
                    </TransitionGroup>

                    <UEmpty v-else :title="t('simple.queueEmpty')" class="py-8">
                      <template #leading>
                        <KodamaPose pose="sleeping" class="w-24" />
                      </template>
                    </UEmpty>
                  </div>
                </Transition>
              </section>

              <section class="space-y-3">
                <div class="flex flex-wrap items-center justify-between gap-3">
                  <button
                    type="button"
                    class="inline-flex items-center gap-2 text-sm font-semibold text-highlighted transition-colors hover:text-default"
                    :aria-expanded="!historyCollapsed"
                    aria-controls="simple-history-section"
                    @click="historyCollapsed = !historyCollapsed"
                  >
                    <UIcon
                      :name="historyCollapsed ? 'i-lucide-chevron-right' : 'i-lucide-chevron-down'"
                      class="size-3.5 text-toned"
                    />
                    <UIcon name="i-lucide-history" class="size-4 text-toned" />
                    <span>{{ historyTitle }}</span>
                  </button>

                  <div v-if="!historyCollapsed" class="flex flex-wrap items-center gap-2">
                    <UPagination
                      v-if="historyPagination.total_pages > 1"
                      :page="historyPagination.page"
                      :total="historyPagination.total"
                      :items-per-page="historyPagination.per_page"
                      :disabled="historyIsLoading"
                      show-edges
                      size="sm"
                      :sibling-count="0"
                      @update:page="
                        (page) =>
                          load(page, {
                            order: 'DESC',
                            perPage: configStore.app.default_pagination,
                          })
                      "
                    />

                    <UButton
                      color="neutral"
                      variant="outline"
                      size="xs"
                      icon="i-lucide-refresh-cw"
                      :loading="historyIsLoading"
                      :disabled="historyIsLoading"
                      @click="
                        () => reload({ order: 'DESC', perPage: configStore.app.default_pagination })
                      "
                    >
                      {{ t('common.refresh') }}
                    </UButton>
                  </div>
                </div>

                <Transition name="section-collapse">
                  <div
                    v-if="!historyCollapsed"
                    id="simple-history-section"
                    class="space-y-3 overflow-hidden"
                  >
                    <div
                      v-if="historyEntries.length > 0"
                      class="grid grid-cols-1 gap-3 lg:grid-cols-2"
                    >
                      <div
                        v-for="item in historyEntries"
                        :key="`history-${historyPagination.page}-${item._id}`"
                        class="ytp-card w-full min-w-0 max-w-full overflow-hidden"
                      >
                        <div class="p-4">
                          <div class="flex min-w-0 flex-col gap-4 sm:flex-row">
                            <figure class="ytp-thumbnail relative w-full shrink-0 sm:w-52">
                              <button
                                v-if="item.filename || isEmbedable(item.url)"
                                type="button"
                                class="play-overlay focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-primary"
                                :aria-label="`${t('common.playVideo')}: ${downloadTitle(item)}`"
                                @click="openPlayer(item)"
                              >
                                <KodamaPlayIcon :embedded="!item.filename" />
                                <MediaThumbnail
                                  :src="resolveThumbnail(item)"
                                  :fallback="show_thumbnail ? getRemoteImage(item) : undefined"
                                  alt=""
                                  loading="lazy"
                                  class="aspect-video h-full w-full object-cover"
                                />
                              </button>

                              <MediaThumbnail
                                v-else
                                :src="resolveThumbnail(item)"
                                :fallback="show_thumbnail ? getRemoteImage(item) : undefined"
                                :alt="item.title || t('simple.videoThumbnail')"
                                loading="lazy"
                                class="aspect-video h-full w-full object-cover"
                              />

                              <span
                                v-if="getDurationLabel(item)"
                                class="absolute top-2 right-2 rounded-full bg-black/70 px-2 py-0.5 text-[11px] font-medium text-white"
                              >
                                {{ getDurationLabel(item) }}
                              </span>
                            </figure>

                            <div class="min-w-0 flex-1 space-y-3">
                              <div class="space-y-2">
                                <UTooltip :text="downloadTitleTooltip(item, t('simple.untitled'))">
                                  <a
                                    :href="item.url"
                                    target="_blank"
                                    rel="noreferrer"
                                    class="block truncate text-sm font-semibold text-highlighted hover:underline"
                                  >
                                    <bdi>{{ downloadTitle(item, t('simple.untitled')) }}</bdi>
                                  </a>
                                </UTooltip>

                                <div class="flex flex-wrap items-center gap-2 text-xs">
                                  <span class="inline-flex items-center gap-1.5 text-toned">
                                    <UIcon
                                      :name="getStatusIcon(item)"
                                      :class="[
                                        'size-3.5 shrink-0',
                                        getStatusClass(item),
                                        getStatusIconAnimation(item),
                                      ]"
                                      aria-hidden="true"
                                    />
                                    <span>{{ getStatusLabel(item) }}</span>
                                  </span>

                                  <UBadge
                                    v-if="
                                      item.retry ||
                                      (item.extras?.retry_attempt && item.extras.retry_attempt > 1)
                                    "
                                    class="min-w-0 whitespace-normal wrap-anywhere"
                                    color="warning"
                                    variant="soft"
                                    size="sm"
                                    icon="i-lucide-rotate-cw"
                                  >
                                    {{
                                      item.retry
                                        ? retryLabel(item.retry)
                                        : t('common.retryCount', {
                                            count: item.extras?.retry_attempt,
                                          })
                                    }}
                                  </UBadge>

                                  <span
                                    class="inline-flex items-center rounded-full border border-default px-2 py-0.5 text-toned"
                                    :date-datetime="item.datetime"
                                    v-rtime="item.datetime"
                                  />

                                  <UBadge
                                    v-if="mediaProfileLabel(item)"
                                    color="neutral"
                                    variant="soft"
                                    size="sm"
                                  >
                                    {{ mediaProfileLabel(item) }}
                                  </UBadge>

                                  <UTooltip
                                    v-if="getRetryAt(item)"
                                    :text="
                                      formatDateTime(getRetryAt(item), locale, { seconds: true })
                                    "
                                  >
                                    <span
                                      class="inline-flex items-center gap-1.5 rounded-full border border-default px-2 py-0.5 text-toned"
                                    >
                                      <template v-if="item.retry">
                                        <UIcon
                                          name="i-lucide-calendar"
                                          class="size-3.5 shrink-0"
                                          aria-hidden="true"
                                        />
                                        {{ t('history.earliestRetry') }}
                                      </template>
                                      <time
                                        :datetime="getRetryAt(item)"
                                        v-rtime="getRetryAt(item)"
                                        class="text-info"
                                      />
                                    </span>
                                  </UTooltip>
                                </div>
                              </div>

                              <p
                                class="line-clamp-3 select-text text-xs leading-5 text-toned wrap-break-word"
                              >
                                <template v-if="item.error || showMessage(item)">
                                  <template v-if="item.error">
                                    <span class="text-error">{{ item.error }}</span>
                                  </template>
                                  <template v-if="showMessage(item)">
                                    <span class="text-error">{{ item.msg }}</span>
                                  </template>
                                </template>
                                <template v-else>
                                  {{ getDescription(item) || t('simple.noDescription') }}
                                </template>
                              </p>

                              <div
                                class="mt-auto flex flex-wrap items-center justify-end gap-2 pt-1"
                              >
                                <UButton
                                  v-if="getDownloadLink(item)"
                                  color="primary"
                                  variant="soft"
                                  size="xs"
                                  icon="i-lucide-download"
                                  external
                                  :href="getDownloadLink(item)"
                                  :download="getDownloadName(item)"
                                >
                                  {{ t('common.download') }}
                                </UButton>

                                <UButton
                                  v-if="item.retry"
                                  color="neutral"
                                  variant="soft"
                                  size="xs"
                                  icon="i-lucide-plus"
                                  @click="createRule(item)"
                                >
                                  {{ t('retries.create') }}
                                </UButton>

                                <UButton
                                  v-if="item.status === 'error'"
                                  color="neutral"
                                  variant="soft"
                                  size="xs"
                                  icon="i-lucide-rotate-cw"
                                  @click="retryItem(item)"
                                >
                                  {{ t('common.retry') }}
                                </UButton>

                                <UButton
                                  v-else-if="!item.filename"
                                  color="neutral"
                                  variant="soft"
                                  size="xs"
                                  icon="i-lucide-rotate-cw"
                                  @click="() => requeueItem(item)"
                                >
                                  {{ t('common.requeue') }}
                                </UButton>

                                <UButton
                                  color="neutral"
                                  variant="outline"
                                  size="xs"
                                  icon="i-lucide-trash"
                                  @click="() => deleteHistoryItem(item)"
                                >
                                  {{ t('common.delete') }}
                                </UButton>
                              </div>
                            </div>
                          </div>
                        </div>
                      </div>
                    </div>

                    <UAlert
                      v-else-if="historyIsLoading"
                      color="info"
                      variant="soft"
                      icon="i-lucide-loader-circle"
                      :title="t('history.loading')"
                    />

                    <UEmpty
                      v-else
                      icon="i-lucide-history"
                      :title="t('simple.historyEmpty')"
                      class="py-8"
                    >
                      <template v-if="queueItems.length > 0" #leading>
                        <KodamaPose pose="collecting" class="w-24" />
                      </template>
                    </UEmpty>

                    <div v-if="historyPagination.total_pages > 1" class="flex justify-end py-2">
                      <UPagination
                        :page="historyPagination.page"
                        :total="historyPagination.total"
                        :items-per-page="historyPagination.per_page"
                        :disabled="historyIsLoading"
                        show-edges
                        size="sm"
                        :sibling-count="0"
                        @update:page="
                          (page) =>
                            load(page, {
                              order: 'DESC',
                              perPage: configStore.app.default_pagination,
                            })
                        "
                      />
                    </div>
                  </div>
                </Transition>
              </section>
            </section>
          </Transition>

          <UModal
            v-if="videoItem"
            :open="videoOpen"
            :title="t('simple.video')"
            :dismissible="true"
            :ui="{
              content: lightsOut ? 'w-full sm:max-w-5xl shadow-2xl' : 'w-full sm:max-w-5xl',
              body: 'p-0',
            }"
            @update:open="handleVideoOpenChange"
          >
            <template #body>
              <LazyVideoPlayer
                type="default"
                :isMuted="false"
                autoplay="true"
                :isControls="true"
                :item="videoItem"
                class="w-full"
                @closeModel="() => requestCloseVideo()"
                @error="async (error: string) => await box.alert(error)"
                @playback-state-change="(playing: boolean) => (playingNow = playing)"
              />
            </template>
          </UModal>

          <UModal
            v-if="embedUrl"
            :open="Boolean(embedUrl)"
            :title="t('simple.embed')"
            :dismissible="true"
            :ui="{ content: 'w-full sm:max-w-5xl', body: 'p-0' }"
            @update:open="(open) => !open && closePlayer()"
          >
            <template #body>
              <LazyEmbedPlayer :url="embedUrl" @closeModel="closePlayer" />
            </template>
          </UModal>

          <AccountModal v-model:open="accountOpen" />
          <Dialog />
        </div>
      </div>
    </AppRoot>
  </div>
</template>

<script setup lang="ts">
import type { DropdownMenuItem } from '@nuxt/ui';
import { computed, nextTick, onBeforeUnmount, ref, toRef, watch } from 'vue';
import { useStorage } from '@vueuse/core';
import type { item_request } from '~/types/item';
import type { ItemStatus, StoreItem } from '~/types/store';
import AppRoot from '~/components/AppRoot.vue';
import AccountModal from '~/components/AccountModal.vue';
import Shutdown from '~/components/shutdown.vue';
import { useConfirm } from '~/composables/useConfirm';
import { useDialog } from '~/composables/useDialog';
import { useDirtyCloseGuard } from '~/composables/useDirtyCloseGuard';
import { downloadTitleTooltip, useDownloadTitle } from '~/composables/useDownloadTitle';
import { useHistoryState } from '~/composables/useHistoryState';
import { useRetries } from '~/composables/useRetries';
import { useMediaQuery } from '~/composables/useMediaQuery';
import { usePresetOptions } from '~/composables/usePresetOptions';
import { useNotification } from '~/composables/useNotification';
import { formatDateTime } from '~/utils/date';
import { getEmbedable, isEmbedable } from '~/utils/embedable';
import { mediaProfileLabel } from '~/utils/mediaProfile';
import {
  ag,
  formatTime,
  getHistoryImage,
  getImage,
  getRemoteImage,
  getRetryAt,
  isDownloadSkipped,
  makeDownload,
  request,
  ucFirst,
} from '~/utils';
const { locale, t } = useI18n();

definePageMeta({ layout: 'empty' });

const configStore = useYtpConfig();
const stateStore = useQueueState();
const socketStore = useAppSocket();
const toast = useNotification();
const { downloadTitle } = useDownloadTitle();
const dlFields = useStorage<Record<string, any>>('dl_fields', {});
const show_thumbnail = useStorage<boolean>('show_thumbnail', true);
const autoRefreshEnabled = useStorage<boolean>('queue_auto_refresh', true);
const autoRefreshDelay = useStorage<number>('queue_auto_refresh_delay', 10000);
const queueCollapsed = useStorage<boolean>('simple_queue_collapsed', false);
const historyCollapsed = useStorage<boolean>('simple_history_collapsed', false);
const isMobile = useMediaQuery({ maxWidth: 1024 });
const box = useConfirm();
const app_shutdown = ref<boolean>(false);
const { alertDialog, confirmDialog } = useDialog();
const auth = useAuth();
const authVisible = computed(() => auth.status.value?.disabled !== true);
const accountLabel = computed(() => auth.status.value?.user?.username || t('auth.account'));
const accountOpen = ref(false);
const logout = async (): Promise<void> => {
  await auth.logout();
  await navigateTo('/login');
};
const accountMenu = (openSettings: () => void): DropdownMenuItem[][] => {
  const items: DropdownMenuItem[] = [
    ...(authVisible.value
      ? [
          {
            label: t('auth.account'),
            icon: 'i-lucide-user-round',
            onSelect: (): void => {
              accountOpen.value = true;
            },
          },
        ]
      : []),
    {
      label: t('common.webuiSettings'),
      icon: 'i-lucide-settings-2',
      onSelect: (): void => {
        void openSettings();
      },
    },
  ];

  const actions: DropdownMenuItem[] = [
    ...(authVisible.value
      ? [
          {
            label: t('auth.logout'),
            icon: 'i-lucide-log-out',
            color: 'error' as const,
            onSelect: (): void => {
              void logout();
            },
          },
        ]
      : []),
    ...(true === configStore.app.is_native
      ? [
          {
            label: t('common.shutdown'),
            icon: 'i-lucide-power',
            color: 'error' as const,
            onSelect: (): void => {
              void shutdownApp();
            },
          },
        ]
      : []),
  ];

  return actions.length > 0 ? [items, actions] : [items];
};

const shutdownApp = async (): Promise<void> => {
  if (false === configStore.app.is_native) {
    await alertDialog({
      title: t('app.shutdown.unavailable'),
      message: t('app.shutdown.unavailableDesc'),
    });
    return;
  }

  const { status } = await confirmDialog({
    title: t('app.shutdown.confirmTitle'),
    message: t('app.shutdown.confirmMessage'),
  });

  if (false === status) {
    return;
  }

  try {
    const resp = await fetch('/api/system/shutdown', { method: 'POST' });
    if (!resp.ok) {
      const body = await resp.json();
      await alertDialog({
        title: t('app.shutdown.failedTitle'),
        message: t('app.shutdown.failedMessage', {
          reason: body.error || String(resp.statusText || resp.status),
        }),
      });
      return;
    }
    app_shutdown.value = true;
    await nextTick();
  } catch (e: any) {
    await alertDialog({
      title: t('app.shutdown.failedTitle'),
      message: t('app.shutdown.failedMessage', { reason: String(e.message || e) }),
    });
  }
};

const app = toRef(configStore, 'app');
const paused = toRef(configStore, 'paused');
const presets = toRef(configStore, 'presets');
const { selectItems: presetItems } = usePresetOptions(presets);
const {
  items: historyItems,
  pagination,
  isLoading,
  load,
  reload,
  remove,
  retryLabel,
  reset,
  retryItem: retryHistoryItem,
} = useHistoryState();
const { createRule } = useRetries();

const embedUrl = ref('');
const videoItem = ref<StoreItem | null>(null);
const playingNow = ref(false);
const autoRefreshInterval = ref<ReturnType<typeof setInterval> | null>(null);
const hadSocketDisconnect = ref(false);
const videoOpen = computed<boolean>({
  get: () => Boolean(videoItem.value),
  set: (value: boolean) => {
    if (value) {
      return;
    }

    closePlayer();
  },
});

const formUrl = ref('');
const formPreset = ref(app.value.default_preset || '');
const addInProgress = ref(false);
const submitError = ref('');
const showExtras = ref(false);
const isRefreshing = ref(false);
const historyInitialized = ref(false);

const downloadingStatuses: ReadonlySet<ItemStatus | null> = new Set([
  'downloading',
  'postprocessing',
  'preparing',
]);

const historyPagination = computed(() => pagination.value);
const historyIsLoading = computed(() => isLoading.value);
const queueItems = computed<StoreItem[]>(() => Object.values(stateStore.queue));
const queueCount = computed(() => stateStore.count());
const historyCount = computed(() => historyPagination.value.total);
const queueTitle = computed(() =>
  queueCount.value > 0 ? `${t('common.queue')} (${queueCount.value})` : t('common.queue'),
);
const historyTitle = computed(() =>
  historyCount.value > 0 ? `${t('common.history')} (${historyCount.value})` : t('common.history'),
);
const historyEntries = computed<StoreItem[]>(() => historyItems.value);
const hasAnyItems = computed(() => queueItems.value.length > 0 || historyEntries.value.length > 0);
const showSections = computed(
  () => hasAnyItems.value || historyIsLoading.value || !socketStore.isConnected,
);
const isFormDisabled = computed(() => addInProgress.value);
const lightsOut = computed(() => Boolean(videoItem.value && playingNow.value));
const formContainerClass = computed(() => {
  if (showSections.value) {
    return 'max-w-full';
  }

  return 'max-w-2xl simple-form-center';
});
const greetingMessage = computed(() => {
  const hour = new Date().getHours();

  if (hour >= 5 && hour < 12) {
    return t('simple.greetingMorning');
  }

  if (hour >= 12 && hour < 17) {
    return t('simple.greetingAfternoon');
  }

  if (hour >= 17 && hour < 21) {
    return t('simple.greetingEvening');
  }

  return t('simple.greetingNight');
});
const sortedDLFields = computed(() =>
  [...configStore.dl_fields].sort((left, right) => (left.order || 0) - (right.order || 0)),
);

const refreshQueue = async (): Promise<void> => {
  if (isRefreshing.value) {
    return;
  }

  isRefreshing.value = true;

  try {
    await stateStore.loadQueue();
  } catch (error) {
    console.error('Failed to refresh queue:', error);
  } finally {
    isRefreshing.value = false;
  }
};

const loadMoreQueue = async (): Promise<void> => {
  if (isRefreshing.value) {
    return;
  }

  isRefreshing.value = true;

  try {
    await stateStore.loadMore();
  } catch (error) {
    console.error('Failed to load more queue items:', error);
    toast.error(t('common.failedLoadMore'));
  } finally {
    isRefreshing.value = false;
  }
};

const startAutoRefresh = (): void => {
  if (autoRefreshInterval.value) {
    clearInterval(autoRefreshInterval.value);
  }

  if (!autoRefreshEnabled.value || socketStore.isConnected) {
    return;
  }

  autoRefreshInterval.value = setInterval(async () => {
    if (!socketStore.isConnected && autoRefreshEnabled.value) {
      await refreshQueue();
    }
  }, autoRefreshDelay.value);
};

const stopAutoRefresh = (): void => {
  if (!autoRefreshInterval.value) {
    return;
  }

  clearInterval(autoRefreshInterval.value);
  autoRefreshInterval.value = null;
};

const addDownload = async (): Promise<void> => {
  const url = formUrl.value.trim();
  submitError.value = '';

  if (!url) {
    submitError.value = t('common.enterValidUrl');
    return;
  }

  let cli = '';
  const dlFieldsExtra = ['--no-download-archive'];

  const is_valid = (dl_field: string): boolean => {
    if (dlFieldsExtra.includes(dl_field)) {
      return true;
    }

    if (configStore.dl_fields && configStore.dl_fields.length > 0) {
      return configStore.dl_fields.some((field) => dl_field === field.field);
    }

    return false;
  };

  if (dlFields.value && Object.keys(dlFields.value).length > 0) {
    const joined = [];

    for (const [key, value] of Object.entries(dlFields.value)) {
      if (false === is_valid(key)) {
        continue;
      }

      if ([undefined, null, '', false].includes(value as any)) {
        continue;
      }

      const keyRegex = new RegExp(`(^|\\s)${key}(\\s|$)`);

      if (cli && keyRegex.test(cli)) {
        continue;
      }

      joined.push(true === value ? `${key}` : `${key} ${value}`);
    }

    if (joined.length > 0) {
      cli = joined.join(' ');
    }
  }

  const payload: item_request[] = [
    {
      url,
      preset: formPreset.value || app.value.default_preset,
      cli: cli || '',
      auto_start: true,
    },
  ];

  try {
    addInProgress.value = true;

    const response = await request('/api/history', {
      method: 'POST',
      body: JSON.stringify(payload),
    });

    const data = await response.json();

    if (!response.ok) {
      submitError.value = t('common.errorPrefix', {
        msg: data?.error || t('queue.failedToAdd'),
      });
      return;
    }

    let had_errors = false;
    const errors: string[] = [];

    if (200 === response.status && Array.isArray(data)) {
      data.forEach((item: Record<string, any>) => {
        if (false !== item.status) {
          return;
        }

        had_errors = true;

        if (item?.hidden) {
          return;
        }

        const message = t('common.errorPrefix', { msg: item.msg || t('queue.failedToAdd') });
        errors.push(message);
      });
    }

    submitError.value = errors.join('\n');

    if (202 === response.status) {
      toast.success(data.message, { timeout: 2000 });
    }

    if (false === had_errors) {
      formUrl.value = '';
      formPreset.value = app.value.default_preset || '';
      dlFields.value = {};
    }
  } catch (error) {
    const message = error instanceof Error ? error.message : t('queue.failedToAdd');
    submitError.value = t('common.errorPrefix', { msg: message });
  } finally {
    addInProgress.value = false;
  }
};

const resolveThumbnail = (item: StoreItem): string => {
  if (!show_thumbnail.value) {
    return '';
  }

  if (historyEntries.value.some((entry) => entry._id === item._id)) {
    return getHistoryImage(item);
  }

  return getImage(configStore.app.download_path, item);
};

const openPlayer = (item: StoreItem): void => {
  if (item.filename) {
    videoItem.value = item;
    return;
  }

  if (!isEmbedable(item.url)) {
    return;
  }

  const embed = getEmbedable(item.url);
  if (embed) {
    embedUrl.value = embed;
  }
};

const closePlayer = (): void => {
  playingNow.value = false;
  embedUrl.value = '';
  videoItem.value = null;
};

const { handleOpenChange: handleVideoOpenChange, requestClose: requestCloseVideo } =
  useDirtyCloseGuard(videoOpen, {
    dirty: playingNow,
    preferenceKey: 'player',
    title: t('common.closePlayer'),
    message: t('common.closePlayerDesc'),
    confirmText: t('common.closePlayer'),
    cancelText: t('common.keepPlaying'),
    onDiscard: async () => {
      closePlayer();
    },
  });

const getDescription = (item: StoreItem): string => {
  const direct = (item.description ?? '').toString().trim();
  if (direct) {
    return direct;
  }

  const extrasDescription = ag<string | null>(item, 'extras.description', null)?.toString().trim();
  if (extrasDescription) {
    return extrasDescription;
  }

  const errorDescription = item.error?.trim();
  if (errorDescription) {
    return errorDescription;
  }

  const message = ag<string | null>(item, 'msg', null)?.toString().trim();
  if (message) {
    return message;
  }

  return '';
};

const getDurationLabel = (item: StoreItem): string | null => {
  const duration = ag<number | null>(item, 'extras.duration', null);
  if (duration == null || Number.isNaN(duration) || duration <= 0) {
    return null;
  }

  return formatTime(duration);
};

const statusOverrides: Record<string, string> = {
  downloading: 'common.downloading',
  postprocessing: 'simple.statusPostprocessing',
  preparing: 'simple.statusPreparing',
  finished: 'common.completed',
  error: 'common.error',
  cancelled: 'common.cancelled',
  not_live: 'simple.statusNotLive',
  skip: 'common.skipped',
};

const getStatusLabel = (item: StoreItem): string => {
  if (item.status === null) {
    return t('common.queued');
  }

  if (isDownloadSkipped(item)) {
    return t('history.downloadSkipped');
  }

  if (item.status === 'error' && item.filename) {
    return t('history.partialError');
  }

  const key = statusOverrides[item.status];
  return key ? t(key) : ucFirst(item.status.replace(/_/g, ' '));
};

const getStatusIcon = (item: StoreItem): string => {
  if (!item.auto_start) {
    return 'i-lucide-clock-3';
  }

  if (item.status === null && paused.value === true) {
    return 'i-lucide-circle-pause';
  }

  if (item.status === null) {
    return 'i-lucide-circle-question-mark';
  }

  if (isDownloadSkipped(item)) {
    return 'i-lucide-circle-slash';
  }

  if (item.status === 'downloading' && item.is_live) {
    return 'i-lucide-globe';
  }

  const map: Record<string, string> = {
    downloading: 'i-lucide-download',
    postprocessing: 'i-lucide-settings-2',
    preparing: 'i-lucide-loader-circle',
    finished: 'i-lucide-circle-check',
    error: 'i-lucide-triangle-alert',
    cancelled: 'i-lucide-circle-x',
    not_live: 'i-lucide-clock-3',
    skip: 'i-lucide-circle-slash',
  };

  return map[item.status] ?? 'i-lucide-circle-question-mark';
};

const getStatusIconAnimation = (item: StoreItem): string => {
  const icon = getStatusIcon(item);

  return ['i-lucide-globe', 'i-lucide-settings-2', 'i-lucide-loader-circle'].includes(icon)
    ? 'animate-spin'
    : '';
};

const getStatusClass = (item: StoreItem): string => {
  if (item.status === null) {
    return 'text-toned';
  }

  if (isDownloadSkipped(item)) {
    return 'text-info';
  }

  if (item.status === 'error' && item.filename) {
    return 'text-warning';
  }

  const map: Record<string, string> = {
    downloading: 'text-info',
    postprocessing: 'text-info',
    preparing: 'text-info',
    finished: 'text-success',
    error: 'text-error',
    cancelled: 'text-toned',
    not_live: 'text-warning',
    skip: 'text-toned',
  };

  return map[item.status] ?? 'text-info';
};

const percentPipe = (value: number | null): string => {
  if (value === null || Number.isNaN(value)) {
    return '00.00';
  }

  return parseFloat(String(value)).toFixed(2);
};

const ETAPipe = (value: number | null): string => {
  if (value === null || value === 0) {
    return t('common.live');
  }

  if (value < 60) {
    return `${Math.round(value)}${t('common.secAbbr')}`;
  }

  if (value < 3600) {
    return `${Math.floor(value / 60)}${t('common.minAbbr')} ${Math.round(value % 60)}${t('common.secAbbr')}`;
  }

  const hours = Math.floor(value / 3600);
  const minutes = value % 3600;
  return `${hours}${t('common.hourAbbr')} ${Math.floor(minutes / 60)}${t('common.minAbbr')} ${Math.round(minutes % 60)}${t('common.secAbbr')}`;
};

const speedPipe = (value: number | null): string => {
  if (value === null || value === 0) {
    return `0 ${t('common.kib')}${t('common.perSec')}`;
  }

  const k = 1024;
  const dm = 2;
  const sizes = ['bytes', 'kib', 'mib', 'gib', 'tib', 'pib', 'eib', 'zib', 'yib'] as const;
  const i = Math.floor(Math.log(value) / Math.log(k));
  return `${parseFloat((value / Math.pow(k, i)).toFixed(dm))} ${t(`common.${sizes[i]}`)}${t('common.perSec')}`;
};

const updateProgress = (item: StoreItem): string => {
  let text = '';

  if (!item.auto_start) {
    return t('queue.manualStart');
  }

  if (item.status === null && paused.value === true) {
    return t('queue.globalPause');
  }

  if (item.status === 'postprocessing') {
    return t('queue.postProcessing');
  }

  if (item.status === 'preparing') {
    return ag(item, 'extras.external_downloader')
      ? t('queue.externalDownloader')
      : t('queue.preparing');
  }

  if (item.status !== null && item.is_live && !item.speed) {
    return t('queue.recordingLive');
  }

  if (item.status !== null) {
    text += item.percent && !item.is_live ? `${percentPipe(item.percent)}%` : t('common.live');
  }

  text += item.speed ? ` - ${speedPipe(item.speed)}` : t('queue.waiting');

  if (item.status !== null && item.eta) {
    text += ` - ${ETAPipe(item.eta)}`;
  }

  return text;
};

const progressWidth = (item: StoreItem): string => {
  if (!item.auto_start || (null === item.status && true === paused.value)) {
    return '0%';
  }

  if (
    'postprocessing' === item.status ||
    'started' === item.status ||
    'preparing' === item.status
  ) {
    return '100%';
  }

  if (!item.percent || item.is_live) {
    return '100%';
  }

  return `${percentPipe(item.percent)}%`;
};

const progressIcon = (item: StoreItem): string => {
  if (null != item.status && item.is_live && !item.speed) {
    return 'i-lucide-loader-circle';
  }

  if ('postprocessing' === item.status) {
    return 'i-lucide-settings-2';
  }

  return '';
};

const getDownloadLink = (item: StoreItem): string => {
  if (!item.filename) {
    return '';
  }

  return makeDownload(app.value, item);
};

const getDownloadName = (item: StoreItem): string => {
  if (!item.filename) {
    return t('common.download');
  }

  const segments = item.filename.split('/');
  return segments[segments.length - 1] || t('common.download');
};

const retryItem = async (item: StoreItem): Promise<void> => {
  await retryHistoryItem(item);
  if (!socketStore.isConnected) await refreshQueue();
};

const requeueItem = async (item: StoreItem): Promise<void> => {
  if (!item.url) {
    toast.error(t('simple.abilityRequeue'));
    return;
  }

  const payload: item_request = {
    url: item.url,
    preset: item.preset || app.value.default_preset,
    folder: item.folder,
    template: item.template,
    cookies: item.cookies,
    cli: item.cli,
    auto_start: item.auto_start ?? true,
  };

  if (item.extras && Object.keys(item.extras).length > 0) {
    payload.extras = JSON.parse(JSON.stringify(item.extras));
  }

  await remove({ ids: [item._id], removeFile: false });
  await reload({ order: 'DESC', perPage: configStore.app.default_pagination });
  await stateStore.addDownload(payload);
};

const deleteHistoryItem = async (item: StoreItem): Promise<void> => {
  await remove({ ids: [item._id], removeFile: app.value.remove_files });
  await reload({ order: 'DESC', perPage: configStore.app.default_pagination });
  toast.info(t('simple.removedFromHistory'));
};

const showMessage = (item: StoreItem): boolean => {
  if (!item?.msg || item.msg === item?.error) {
    return false;
  }

  return (item.msg?.length || 0) > 0;
};

const init = async (): Promise<void> => {
  historyInitialized.value = true;
  await Promise.allSettled([
    refreshQueue(),
    load(1, { order: 'DESC', perPage: configStore.app.default_pagination }),
  ]);

  if (!socketStore.isConnected && autoRefreshEnabled.value) {
    startAutoRefresh();
  }
};

onBeforeUnmount(() => {
  reset();
  stopAutoRefresh();
});

watch(
  () => socketStore.isConnected,
  (connected) => {
    if (connected) {
      stopAutoRefresh();

      if (hadSocketDisconnect.value) {
        hadSocketDisconnect.value = false;
        refreshQueue();
      }

      return;
    }

    hadSocketDisconnect.value = true;

    if (autoRefreshEnabled.value) {
      startAutoRefresh();
    }
  },
);

watch(autoRefreshEnabled, (enabled) => {
  if (enabled && !socketStore.isConnected) {
    startAutoRefresh();
    return;
  }

  stopAutoRefresh();
});

watch(autoRefreshDelay, () => {
  if (autoRefreshEnabled.value && !socketStore.isConnected) {
    startAutoRefresh();
  }
});

watch(
  () => app.value.default_preset,
  (value) => {
    if (!formPreset.value) {
      formPreset.value = value || '';
    }
  },
);

watch(
  () => app.value.default_pagination,
  (value, oldValue) => {
    if (!configStore.is_loaded || value === oldValue || !historyInitialized.value) {
      return;
    }

    load(1, { order: 'DESC', perPage: configStore.app.default_pagination });
  },
);
</script>

<style scoped>
.simple-form-center {
  transform: translateY(24vh);
}

.queue-fade-enter-active,
.queue-fade-leave-active {
  transition:
    opacity 0.28s ease,
    transform 0.32s ease;
}

.queue-fade-enter-from,
.queue-fade-leave-to {
  opacity: 0;
  transform: translateY(14px);
}

.section-collapse-enter-active,
.section-collapse-leave-active {
  transition:
    opacity 0.22s ease,
    transform 0.24s ease,
    max-height 0.28s ease;
}

.section-collapse-enter-from,
.section-collapse-leave-to {
  opacity: 0;
  transform: translateY(-6px);
  max-height: 0;
}

.section-collapse-enter-to,
.section-collapse-leave-from {
  opacity: 1;
  transform: translateY(0);
  max-height: 2000px;
}

.queue-card-enter-active,
.queue-card-leave-active {
  transition:
    opacity 0.24s ease,
    transform 0.28s ease;
}

.queue-card-enter-from,
.queue-card-leave-to {
  opacity: 0;
  transform: translateY(10px);
}

.queue-card-leave-active {
  position: absolute;
}

@media (max-width: 768px) {
  .simple-form-center {
    transform: translateY(16vh);
  }
}
</style>
