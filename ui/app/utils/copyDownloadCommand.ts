import { useNotification } from '~/composables/useNotification';
import type { StoreItem } from '~/types/store';
import { copyText, ensure_api_success, request, to_api_error } from '~/utils';

export const copyDownloadCommand = async (item: StoreItem): Promise<void> => {
  const toast = useNotification();
  const { url, preset, folder, cookies, template, cli } = item;
  try {
    const response = await request('/api/yt-dlp/command', {
      method: 'POST',
      body: JSON.stringify({ url, preset, folder, cookies, template, cli }),
    });
    await ensure_api_success(response);
    const { command } = await response.json();
    if (typeof command !== 'string' || !command.trim()) {
      toast.error(useNuxtApp().$i18n.t('common.copyFailed'));
      return;
    }
    copyText(`yt-dlp ${command}`);
  } catch (error) {
    toast.error(to_api_error(error).message);
  }
};
