import palettes from './palettes.json';
import { modes, resolvePalette, type Theme } from './palette';

export const defaultTheme = 'default';
export const storageKey = 'ytptube:theme';
export const themes: Theme[] = palettes;
export const catalog = themes.map(({ id, name }) => ({ id, label: name }));

export function themeCSS() {
  return themes
    .flatMap((theme) =>
      modes.map((mode) => {
        const selector = `[data-ytp-theme="${theme.id}"]`;
        const selectors =
          mode === 'light' ? selector : `:root.dark${selector}, :root.dark ${selector}`;
        const properties = Object.entries(resolvePalette(theme[mode], mode))
          .map(([key, value]) => `--theme-${key}:${value}`)
          .join(';');
        return `${selectors}{${properties}}`;
      }),
    )
    .join('\n');
}

export function themeStartupScript() {
  return `try {
  const theme = localStorage.getItem(${JSON.stringify(storageKey)});
  if (${JSON.stringify(catalog.map(({ id }) => id))}.includes(theme)) {
    document.documentElement.dataset.ytpTheme = theme;
  }
} catch {}`;
}
