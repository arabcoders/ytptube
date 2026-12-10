import { readFile } from 'node:fs/promises';
import { addTemplate, defineNuxtModule } from '@nuxt/kit';
import { catalog, defaultTheme, storageKey, themeCSS, themeStartupScript } from './catalog';

export default defineNuxtModule({
  meta: { name: 'ytptube-themes' },
  setup(_options, nuxt) {
    const css = addTemplate({ filename: 'ytptube-themes.css', getContents: themeCSS, write: true });
    nuxt.options.css.unshift(css.dst);
    addTemplate({
      filename: 'ytptube-theme-catalog.ts',
      write: true,
      getContents: () => `
export const catalog = ${JSON.stringify(catalog)};
export const defaultTheme = ${JSON.stringify(defaultTheme)};
export const storageKey = ${JSON.stringify(storageKey)};
`,
    });

    nuxt.options.app.head.script ??= [];
    nuxt.options.app.head.script.push({ innerHTML: themeStartupScript(), tagPriority: 'critical' });

    const loading = addTemplate({
      filename: 'ytptube-loading.html',
      write: true,
      async getContents() {
        const [html, mascot] = await Promise.all([
          readFile(new URL('../../app/spa-loading-template.html', import.meta.url), 'utf8'),
          readFile(new URL('../../app/assets/brand/kodama-waving.svg', import.meta.url), 'utf8'),
        ]);
        return html.replace('<!-- kodama-waving -->', mascot.trim());
      },
    });
    nuxt.options.spaLoadingTemplate = loading.dst;
  },
});
