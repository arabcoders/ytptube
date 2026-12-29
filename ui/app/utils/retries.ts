import type { ImportedItem } from '~/types';
import type { RetryDefaults, RetryInput, RetryLabels } from '~/types/retries';
import { decode, encode } from '~/utils';

export const retryInput = (rule: Partial<RetryInput> = {}): RetryInput => ({
  name: rule.name ?? '',
  description: rule.description ?? '',
  extractor: rule.extractor ?? '',
  pattern: rule.pattern ?? '',
  regex: rule.regex ?? false,
  delays: [...(rule.delays ?? [])],
  attempts: rule.attempts ?? null,
  fresh: rule.fresh ?? null,
  priority: rule.priority ?? 0,
  enabled: rule.enabled ?? true,
});

export const exportRetry = (rule: RetryInput): string =>
  encode({ ...retryInput(rule), _type: 'retry', _version: '1.0' });

export const importRetry = (value: string): RetryInput | null => {
  let item: ImportedItem & RetryInput;
  try {
    item = decode(value.trim()) as ImportedItem & RetryInput;
  } catch {
    return null;
  }

  if (
    item?._type !== 'retry' ||
    item._version !== '1.0' ||
    typeof item.name !== 'string' ||
    typeof item.description !== 'string' ||
    typeof item.extractor !== 'string' ||
    typeof item.pattern !== 'string' ||
    typeof item.regex !== 'boolean' ||
    !Array.isArray(item.delays) ||
    !item.delays.every((delay) => Number.isInteger(delay) && delay >= 0) ||
    !(item.attempts === null || (Number.isInteger(item.attempts) && item.attempts >= 0)) ||
    !(item.fresh === null || typeof item.fresh === 'boolean') ||
    !Number.isInteger(item.priority) ||
    typeof item.enabled !== 'boolean'
  ) {
    return null;
  }
  return retryInput(item);
};

export const retryDuration = (seconds: number, t: (key: string) => string): string => {
  if (!Number.isInteger(seconds) || seconds < 0) return '';
  if (seconds === 0) return t('common.immediate');
  const hours = Math.floor(seconds / 3600);
  const minutes = Math.floor((seconds % 3600) / 60);
  const rest = seconds % 60;
  return [
    hours && `${hours}${t('common.hourAbbr')}`,
    minutes && `${minutes}${t('common.minAbbr')}`,
    rest && `${rest}${t('common.secAbbr')}`,
  ]
    .filter(Boolean)
    .join(' ');
};

export const defaultLabels = (
  values: RetryDefaults | undefined,
  t: (key: string) => string,
): RetryLabels => {
  const label = t('common.defaultSource');
  if (!values) return { attempts: label, delay: label, fresh: label };
  return {
    attempts: `${label} (${values.attempts})`,
    delay: `${label} (${retryDuration(values.delay, t)})`,
    fresh: `${label} (${values.fresh ? t('common.yesLabel') : t('common.noLabel')})`,
  };
};

export const delayLabel = (delays: number[], t: (key: string) => string) =>
  delays.map((delay) => retryDuration(delay, t)).join(' -> ');

export const attemptOptions = (
  limit: number,
  selected: number,
  search: string,
  t: (key: string) => string,
) => {
  const attempts = new Set(Array.from({ length: Math.min(limit, 100) }, (_, i) => i + 1));
  for (const value of [selected, Number(search), limit, limit + 1]) {
    if (Number.isInteger(value) && value > 0 && value <= limit + 1) attempts.add(value);
  }
  return [...attempts]
    .sort((a, b) => a - b)
    .map((value) => ({
      value,
      label: `${t('common.retry')} ${value}${value > limit && limit > 0 ? ` (${t('retries.status.exhausted')})` : ''}`,
    }));
};
