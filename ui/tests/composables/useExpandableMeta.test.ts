import { describe, expect, it } from 'bun:test';
import { useExpandableMeta } from '~/composables/useExpandableMeta';

describe('useExpandableMeta', () => {
  it('keeps selected text expanded without blocking other messages', () => {
    const { toggleExpand, isExpanded } = useExpandableMeta();
    const error = document.createElement('button');
    const text = document.createElement('span');
    text.textContent = 'No formats.';
    error.append(text);
    const message = document.createElement('button');
    document.body.append(error, message);
    error.onclick = (event) => toggleExpand('1', 'error', event);
    message.onclick = (event) => toggleExpand('1', 'msg', event);
    const click = () => new window.MouseEvent('click', { bubbles: true, detail: 1 });
    const selection = window.getSelection()!;

    try {
      text.dispatchEvent(click());
      expect(isExpanded('1', 'error')).toBe(true);

      selection.selectAllChildren(text);
      text.dispatchEvent(click());
      expect(isExpanded('1', 'error')).toBe(true);
      message.dispatchEvent(click());
      expect(isExpanded('1', 'msg')).toBe(true);

      selection.collapse(text, 0);
      text.dispatchEvent(click());
      expect(isExpanded('1', 'error')).toBe(false);
    } finally {
      selection.removeAllRanges();
      error.remove();
      message.remove();
    }
  });
});
