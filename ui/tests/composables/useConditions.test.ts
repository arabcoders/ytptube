import { describe, it, expect, beforeEach, mock, spyOn } from 'bun:test';

const successMock = mock(() => {});
const errorMock = mock(() => {});

globalThis.useNotificationStore = () =>
  ({
    add: () => 'test-id',
    markRead: () => {},
  }) as any;

mock.module('~/composables/useNotification', () => ({
  useNotification: () => ({ success: successMock, error: errorMock }),
  default: () => ({ success: successMock, error: errorMock }),
}));

mock.module('~/stores/notification', () => ({
  useNotificationStore: () => ({
    add: () => 'test-id',
    markRead: () => {},
  }),
}));

// eslint-disable-next-line import/first
import { createMockResponse } from '../helpers/mockResponse';
// eslint-disable-next-line import/first
import * as utils from '~/utils/index';
// eslint-disable-next-line import/first
import { useConditions } from '~/composables/useConditions';
// eslint-disable-next-line import/first
import type { Condition, Pagination } from '~/types/conditions';

const mockCondition: Condition = {
  id: 1,
  name: 'Test Condition',
  filter: 'duration > 60',
  cli: '--format best',
  extras: { test: true },
  enabled: true,
  priority: 10,
  description: 'Test description',
  retry_rules: [11, 12],
};

const mockPagination: Pagination = {
  page: 1,
  per_page: 50,
  total: 1,
  total_pages: 1,
  has_next: false,
  has_prev: false,
};

describe('useConditions', () => {
  beforeEach(() => {
    successMock.mockClear();
    errorMock.mockClear();
  });

  it('remaps portable links', () => {
    const conditions = useConditions();
    const exported = conditions.exportCondition(
      {
        ...mockCondition,
        enabled: false,
        extras: { set_cookies: 'private', set_preset: 'backup' },
      },
      [
        { id: 11, name: 'Network' },
        { id: 12, name: 'Temporary' },
      ],
    );
    expect(exported._type).toBe('retry_condition');
    expect(exported.retry_rules).toEqual(['Network', 'Temporary']);
    expect(exported.extras).toEqual({ set_preset: 'backup' });
    const { item, missing } = conditions.importCondition(exported, [
      { id: 11, name: 'Unrelated' },
      { id: 88, name: 'Network' },
    ]);
    expect(item.retry_rules).toEqual([88]);
    expect(item.enabled).toBe(false);
    expect(missing).toEqual([{ name: 'Temporary' }]);
  });

  it('round trips legacy conditions', () => {
    const conditions = useConditions();
    const { retry_rules: _, ...legacy } = mockCondition;
    const exported = conditions.exportCondition(legacy, []);
    expect(exported._type).toBe('condition');
    expect(exported._version).toBe('1.2');
    expect(conditions.importCondition(exported, []).item.retry_rules).toEqual([]);
    expect(() => conditions.importCondition({ ...legacy, _type: 'retry_condition' }, [])).toThrow();
  });

  it('rejects unavailable links', () => {
    const conditions = useConditions();
    expect(() => conditions.exportCondition(mockCondition, [])).toThrow();
    expect(() => conditions.importCondition({ ...mockCondition, retry_rules: [''] }, [])).toThrow();
  });

  describe('loadConditions', () => {
    it('load_conditions', async () => {
      const requestSpy = spyOn(utils, 'request');
      requestSpy.mockResolvedValueOnce(
        createMockResponse({
          ok: true,
          status: 200,
          jsonData: {
            items: [mockCondition],
            pagination: mockPagination,
          },
        }),
      );

      const conditions = useConditions();
      await conditions.loadConditions();

      expect(conditions.conditions.value[0]).toEqual(mockCondition);
      expect(conditions.pagination.value).toEqual(mockPagination);
      expect(conditions.lastError.value).toBeNull();
      requestSpy.mockRestore();
    });

    it('sort_priority', async () => {
      const items = [
        { ...mockCondition, id: 1, name: 'B', priority: 2 },
        { ...mockCondition, id: 2, name: 'A', priority: 2 },
        { ...mockCondition, id: 3, name: 'C', priority: 1 },
      ];

      const requestSpy = spyOn(utils, 'request');
      requestSpy.mockResolvedValueOnce(
        createMockResponse({
          ok: true,
          status: 200,
          jsonData: {
            items,
            pagination: mockPagination,
          },
        }),
      );

      const conditions = useConditions();
      await conditions.loadConditions();

      const sorted = conditions.conditions.value;
      expect(sorted[0].priority).toBe(2);
      expect(sorted[0].name).toBe('A');
      expect(sorted[1].priority).toBe(2);
      expect(sorted[1].name).toBe('B');
      expect(sorted[2].priority).toBe(1);
      expect(sorted[2].name).toBe('C');
      requestSpy.mockRestore();
    });
  });

  describe('getCondition', () => {
    it('get_condition', async () => {
      const requestSpy = spyOn(utils, 'request');
      requestSpy.mockResolvedValueOnce(
        createMockResponse({
          ok: true,
          status: 200,
          jsonData: mockCondition,
        }),
      );

      const conditions = useConditions();
      const result = await conditions.getCondition(1);

      expect(result).toEqual(mockCondition);
      expect(conditions.lastError.value).toBeNull();
      requestSpy.mockRestore();
    });
  });

  describe('createCondition', () => {
    it('create_condition', async () => {
      const requestSpy = spyOn(utils, 'request');
      requestSpy.mockResolvedValueOnce(
        createMockResponse({
          ok: true,
          status: 200,
          jsonData: mockCondition,
        }),
      );

      const conditions = useConditions();
      const initialTotal = conditions.pagination.value.total;
      const newCondition = { ...mockCondition };
      delete newCondition.id;

      const result = await conditions.createCondition(newCondition);

      expect(result).toEqual(mockCondition);
      expect(conditions.conditions.value).toContainEqual(mockCondition);
      expect(conditions.pagination.value.total).toBeGreaterThanOrEqual(initialTotal);
      requestSpy.mockRestore();
    });
  });

  describe('updateCondition', () => {
    it('update_condition', async () => {
      const requestSpy = spyOn(utils, 'request');
      requestSpy.mockResolvedValueOnce(
        createMockResponse({
          ok: true,
          status: 200,
          jsonData: { ...mockCondition, name: 'Updated Name' },
        }),
      );

      const conditions = useConditions();
      const updated = { ...mockCondition, name: 'Updated Name' };

      const result = await conditions.updateCondition(1, updated);

      expect(result?.name).toBe('Updated Name');
      requestSpy.mockRestore();
    });

    it('strip_update_id', async () => {
      const requestSpy = spyOn(utils, 'request');
      requestSpy.mockResolvedValueOnce(
        createMockResponse({
          ok: true,
          status: 200,
          jsonData: mockCondition,
        }),
      );

      const conditions = useConditions();
      await conditions.updateCondition(1, mockCondition);

      const requestBody = JSON.parse((requestSpy.mock.calls[0][1] as any).body);
      expect('id' in requestBody).toBe(false);
      requestSpy.mockRestore();
    });
  });

  describe('patchCondition', () => {
    it('patch_condition', async () => {
      const requestSpy = spyOn(utils, 'request');
      requestSpy.mockResolvedValueOnce(
        createMockResponse({
          ok: true,
          status: 200,
          jsonData: { ...mockCondition, enabled: false },
        }),
      );

      const conditions = useConditions();
      const result = await conditions.patchCondition(1, { enabled: false });

      expect(result?.enabled).toBe(false);
      requestSpy.mockRestore();
    });
  });

  describe('deleteCondition', () => {
    it('delete_condition', async () => {
      const requestSpy = spyOn(utils, 'request');
      requestSpy.mockResolvedValueOnce(
        createMockResponse({
          ok: true,
          status: 200,
          jsonData: mockCondition,
        }),
      );

      const conditions = useConditions();
      const initialTotal = conditions.pagination.value.total;

      const result = await conditions.deleteCondition(mockCondition.id!);

      expect(result).toBe(true);
      expect(conditions.pagination.value.total).toBe(Math.max(0, initialTotal - 1));
      requestSpy.mockRestore();
    });
  });

  describe('testCondition', () => {
    it('test_condition', async () => {
      const testResponse = {
        status: true,
        condition: 'duration > 60',
        data: { duration: 120 },
      };

      const requestSpy = spyOn(utils, 'request');
      requestSpy.mockResolvedValueOnce(
        createMockResponse({
          ok: true,
          status: 200,
          jsonData: testResponse,
        }),
      );

      const conditions = useConditions();
      const result = await conditions.testCondition({
        url: 'https://example.com/video',
        condition: 'duration > 60',
      });

      expect(result).toEqual(testResponse);
      requestSpy.mockRestore();
    });

    it('store_test_error', async () => {
      const requestSpy = spyOn(utils, 'request');
      requestSpy.mockResolvedValueOnce(
        createMockResponse({
          ok: false,
          status: 400,
          jsonData: { error: 'Invalid URL' },
        }),
      );

      const conditions = useConditions();
      const result = await conditions.testCondition({
        url: 'invalid',
        condition: 'test',
      });

      expect(result).toBeNull();
      expect(conditions.lastError.value).toBe('Invalid URL');
      requestSpy.mockRestore();
    });
  });
});
