export interface Condition {
  id?: number;
  name: string;
  filter: string;
  cli: string;
  extras: Record<string, unknown>;
  enabled: boolean;
  priority: number;
  description: string;
  retry_rules?: readonly number[];
}

export type PortableCondition = Omit<Condition, 'id' | 'retry_rules'> & {
  _type?: string;
  retry_rules?: string[];
};

export type RuleMapping = { name: string; id?: number };

export interface Pagination {
  page: number;
  per_page: number;
  total: number;
  total_pages: number;
  has_next: boolean;
  has_prev: boolean;
}

export interface ConditionTestRequest {
  url?: string;
  condition: string;
  preset?: string;
  extractor?: string;
  retry_attempt?: number;
  retry_limit?: number;
  retry_rule?: string;
  retry_error?: string;
}

export interface ConditionTestResponse {
  status: boolean;
  condition: string;
  data: Record<string, unknown>;
}
