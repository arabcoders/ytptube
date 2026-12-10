import { expect, test } from 'bun:test';
import {
  catalog,
  defaultTheme,
  storageKey,
  themes,
  themeStartupScript,
} from '../../modules/themes/catalog';
import { contrast, mix, modes, resolvePalette } from '../../modules/themes/palette';

test('catalog IDs are unique', () => {
  const ids = [defaultTheme, ...catalog.map(({ id }) => id)];
  expect(new Set(ids).size).toBe(ids.length);
  expect(ids.every((id) => /^[a-z0-9-]+$/.test(id))).toBe(true);
});

test('startup applies saved theme', () => {
  const startup = new Function('localStorage', 'document', themeStartupScript());
  for (const saved of [catalog[0]?.id, defaultTheme, 'removed-theme', null]) {
    const dataset = {};
    startup(
      { getItem: (key: string) => (key === storageKey ? saved : null) },
      { documentElement: { dataset } },
    );
    expect(dataset).toEqual(saved === catalog[0]?.id ? { ytpTheme: saved } : {});
  }
});

for (const theme of themes) {
  for (const mode of modes) {
    test(`${theme.name} ${mode} contrast`, () => {
      const tokens = resolvePalette(theme[mode], mode);
      const surfaces = [tokens.background, tokens.muted, tokens.panel, tokens.selected];

      for (const color of Object.values(tokens)) {
        expect(color).toMatch(/^#[0-9a-f]{6}$/i);
      }
      for (const surface of surfaces) {
        expect(contrast(tokens.foreground, surface)).toBeGreaterThanOrEqual(7);
        expect(contrast(tokens['text-muted'], surface)).toBeGreaterThanOrEqual(4.5);
        expect(contrast(tokens['text-dimmed'], surface)).toBeGreaterThanOrEqual(4.5);
        for (const key of ['action', 'secondary', 'info', 'success', 'warning', 'error'] as const) {
          expect(contrast(tokens[key], mix(surface, tokens[key], 0.15))).toBeGreaterThanOrEqual(
            4.5,
          );
          expect(
            contrast(tokens.background, mix(surface, tokens[key], 0.75)),
          ).toBeGreaterThanOrEqual(4.5);
        }
        expect(contrast(tokens.border, surface)).toBeGreaterThanOrEqual(3);
      }
      expect(new Set([tokens.info, tokens.warning, tokens.error, tokens.success]).size).toBe(4);
      for (const key of ['mascot-headphones', 'mascot-glow'] as const) {
        expect(contrast(tokens[key], '#172b36')).toBeGreaterThanOrEqual(3);
        expect(contrast(tokens[key], '#fff9e9')).toBeGreaterThanOrEqual(3);
      }
    });
  }
}
