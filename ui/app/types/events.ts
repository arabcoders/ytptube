export interface EventSourceMessage {
  id: string;
  event: string;
  data: string;
}

export interface FetchEventSourceInit {
  headers: Record<string, string>;
  signal: AbortSignal;
  openWhenHidden?: boolean;
  onopen: (response: Response) => Promise<void>;
  onmessage: (message: EventSourceMessage) => void;
  onclose?: () => void;
  onerror: (error: unknown) => void;
}
