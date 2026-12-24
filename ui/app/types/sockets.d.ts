import type { ItemStatus, StoreItem } from './store';
import type { ToolboxJob } from './toolbox';

export type ItemProgress = {
  _id: string;
  status: ItemStatus;
  percent?: number | null;
  speed?: string | null;
  eta?: string | null;
  downloaded_bytes?: number | null;
  total_bytes?: number | null;
  msg?: string | null;
};

export type Event = {
  id: string;
  created_at: string;
  event: string;
  title: string | null;
  message: string | null;
  data: Record<string, unknown>;
};

export type EventPayload<T> = Event & { data: T };

export type WebSocketEnvelope<T = unknown> = {
  event: string;
  data: T;
};

export type WSEP = {
  connect: null;
  disconnect: null;
  connect_error: { message?: string };
  connected: EventPayload<{ sid: string }>;
  item_added: EventPayload<StoreItem>;
  item_updated: EventPayload<StoreItem>;
  item_progress: EventPayload<ItemProgress>;
  item_cancelled: EventPayload<StoreItem>;
  item_deleted: EventPayload<StoreItem>;
  item_bulk_deleted: EventPayload<{ count: number; status?: string; ids?: string[] }>;
  item_moved: EventPayload<{
    from?: 'queue' | 'history';
    to: 'queue' | 'history';
    item: StoreItem;
  }>;
  queue_reordered: EventPayload<{ ids: string[]; order: string[] }>;
  item_status: EventPayload<{ status?: string; msg?: string; preset?: string }>;
  paused: EventPayload<{ paused?: boolean }>;
  resumed: EventPayload<{ paused?: boolean }>;
  log_info: EventPayload<Record<string, unknown>>;
  log_success: EventPayload<Record<string, unknown>>;
  log_warning: EventPayload<Record<string, unknown>>;
  log_error: EventPayload<Record<string, unknown>>;
  config_update: EventPayload<ConfigUpdatePayload>;
  task_finished: EventPayload<TaskEvent>;
  task_error: EventPayload<TaskEvent>;
  toolbox_job: EventPayload<ToolboxJob>;
};

export type WebSocketClientEmits = {
  add_url: Record<string, unknown>;
  item_cancel: string;
  item_delete: { id: string; remove_file?: boolean };
  item_start: string | string[];
  item_pause: string | string[];
};

type ConfigUpdateAction = 'create' | 'update' | 'delete' | 'replace';

type ConfigFeature = 'presets' | 'dl_fields' | 'conditions' | 'retries' | 'settings';

type ConfigUpdatePayload<T = unknown> = {
  feature: ConfigFeature;
  action: ConfigUpdateAction;
  data: T | Array<T>;
  meta?: Record<string, unknown>;
};

type TaskEvent = {
  task_id?: number | string;
  task_name?: string;
  preset?: string;
  status?: string;
  error?: string;
};

export type { ConfigUpdateAction, ConfigFeature, ConfigUpdatePayload };
