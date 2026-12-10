import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { defineNuxtConfig } from 'nuxt/config';

const faviconHash = createHash('sha256')
  .update(readFileSync(new URL('./public/favicon.ico', import.meta.url)))
  .digest('hex')
  .slice(0, 12);

const faviconSvgHash = createHash('sha256')
  .update(readFileSync(new URL('./public/favicon.svg', import.meta.url)))
  .digest('hex')
  .slice(0, 12);

const appleIconHash = createHash('sha256')
  .update(readFileSync(new URL('./public/apple-touch-icon.png', import.meta.url)))
  .digest('hex')
  .slice(0, 12);

let extraNitro = {};
try {
  const API_URL = process.env.NUXT_API_URL;
  if (API_URL) {
    extraNitro = {
      devProxy: {
        '/api/': {
          target: API_URL,
          changeOrigin: true,
        },
      },
    };
  }
} catch {}

const isProd = 'production' === process.env.NODE_ENV;
const baseURL = isProd ? '/_base_path/' : '/';
export default defineNuxtConfig({
  ssr: false,
  sourcemap: false === isProd,
  devtools: { enabled: true },
  devServer: {
    port: 8082,
    host: '0.0.0.0',
  },
  colorMode: {
    preference: 'dark',
    fallback: 'dark',
    classSuffix: '',
  },
  css: ['~/assets/css/tailwind.css'],
  runtimeConfig: {
    public: {
      APP_ENV: process.env.NODE_ENV,
      wss: process.env.NUXT_PUBLIC_WSS ?? '',
    },
  },
  app: {
    baseURL,
    buildAssetsDir: 'assets',
    head: {
      title: 'Loading | YTPTube',
      meta: [
        { charset: 'utf-8' },
        { name: 'viewport', content: 'width=device-width, initial-scale=1.0, maximum-scale=1.0' },
        { name: 'theme-color', content: '#020817' },
        { name: 'mobile-web-app-capable', content: 'yes' },
        { name: 'apple-mobile-web-app-capable', content: 'yes' },
        { name: 'apple-mobile-web-app-status-bar-style', content: 'default' },
        { name: 'apple-mobile-web-app-title', content: 'YTPTube' },
      ],
      base: { href: '/' },
      link: [
        { rel: 'icon', type: 'image/x-icon', href: `favicon.ico?v=${faviconHash}` },
        { rel: 'icon', type: 'image/svg+xml', href: `favicon.svg?v=${faviconSvgHash}` },
        { rel: 'manifest', href: 'manifest.webmanifest?v=101' },
        {
          rel: 'apple-touch-icon',
          sizes: '180x180',
          href: `apple-touch-icon.png?v=${appleIconHash}`,
        },
        { rel: 'apple-touch-startup-image', href: 'images/logo.png' },
      ],
    },
    pageTransition: { name: 'page', mode: 'out-in' },
  },
  modules: [
    './modules/icon-catalog',
    './modules/themes/module',
    '@nuxt/ui',
    '@vueuse/nuxt',
    '@nuxt/eslint',
    '@nuxtjs/i18n',
    (_, nuxt) => {
      nuxt.options.app.head.meta ??= [];
      nuxt.options.app.head.meta.push({ name: 'ytptube-build', content: nuxt.options.buildId });
    },
  ],

  i18n: {
    compilation: {
      strictMessage: false,
    },
    strategy: 'no_prefix',
    defaultLocale: 'en',
    langDir: 'locales',

    locales: [
      {
        code: 'en',
        name: 'English',
        language: 'en',
        file: 'en.json',
        dir: 'ltr',
      },
      {
        code: 'ar',
        name: 'العربية',
        language: 'ar',
        file: 'ar.json',
        dir: 'rtl',
      },
      {
        code: 'fr',
        name: 'Français',
        language: 'fr',
        file: 'fr.json',
        dir: 'ltr',
      },
      {
        code: 'zh',
        name: '中文',
        language: 'zh',
        file: 'zh.json',
        dir: 'ltr',
      },
      {
        code: 'ja',
        name: '日本語',
        language: 'ja',
        file: 'ja.json',
        dir: 'ltr',
      },
    ],

    detectBrowserLanguage: {
      useCookie: true,
      cookieKey: 'ytptube_locale',
      redirectOn: 'root',
      fallbackLocale: 'en',
    },
  },
  icon: {
    provider: 'none',
    fallbackToApi: false,
    clientBundle: {
      scan: {
        globInclude: ['app/**/*.{vue,ts,js}', 'node_modules/@nuxt/ui/dist/shared/ui*.mjs'],
        globExclude: [
          'dist',
          'build',
          'coverage',
          'test',
          'tests',
          '.*',
          'app/utils/generatedIconCatalog.ts',
        ],
      },
    },
  },
  nitro: {
    sourceMap: false === isProd,
    prerender: {
      // The `/` route already writes `index.html`.
      ignore: ['/index.html'],
    },
    output: {
      publicDir: isProd ? __dirname + '/exported' : __dirname + '/dist',
    },
    ...extraNitro,
  },
  vite: {
    plugins: [
      {
        name: 'ytptube:css-sourcemap',
        config(config) {
          // Nuxt 4.7 still sets the old Vite option (nuxt/nuxt#37334).
          if (config.css?.devSourcemap === undefined) {
            return;
          }

          config.dev ??= {};
          const sourcemap = config.dev.sourcemap;
          if (typeof sourcemap !== 'boolean') {
            config.dev.sourcemap = { css: config.css.devSourcemap, ...sourcemap };
          }
          delete config.css.devSourcemap;
        },
      },
    ],
    optimizeDeps: {
      include: [
        '@microsoft/fetch-event-source',
        '@xterm/addon-fit',
        '@xterm/xterm',
        'cron-parser',
        'marked',
        'marked-base-url',
        'marked-alert',
        'marked-gfm-heading-id',
        'hls.js',
        'assjs',
        '@vue/devtools-kit',
      ],
    },
    server: {
      allowedHosts: true,
    },
    build: {
      chunkSizeWarningLimit: 750,
      rollupOptions: {
        onwarn(warning, warn) {
          if ('SOURCEMAP_BROKEN' === warning.code || 'PLUGIN_TIMINGS' === warning.code) {
            return;
          }

          warn(warning);
        },
      },
    },
  },
  telemetry: false,
  compatibilityDate: '2025-08-03',
  experimental: {
    checkOutdatedBuildInterval: false,
    payloadExtraction: 'client',
    defaults: {
      nuxtLink: {
        prefetchOn: {
          interaction: true,
          visibility: false,
        },
      },
    },
  },
  typescript: {
    typeCheck: true,
  },
});
