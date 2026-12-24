import type { HistoryRetry } from '~/types/store';

export type RetryDefaults = {
  attempts: number;
  delay: number;
  fresh: boolean;
};

export type RetryLabels = Record<keyof RetryDefaults, string>;

export type RetryInput = {
  name: string;
  description: string;
  extractor: string;
  pattern: string;
  regex: boolean;
  delays: number[];
  attempts: number | null;
  fresh: boolean | null;
  priority: number;
  enabled: boolean;
};

export type RetryRule = RetryInput & {
  id: number;
  conditions: { id: number; name: string }[];
};

export type RetryTest = {
  extractor: string;
  error: string;
  attempt: number;
  rule?: RetryInput & { id?: number };
};

export type RetryResult = Omit<HistoryRetry, 'rule' | 'status'> & {
  rule: { id: number | null; name: string } | null;
  condition: { id: number; name: string } | null;
  status: Exclude<HistoryRetry['status'], 'waiting'>;
  priority: number;
};
