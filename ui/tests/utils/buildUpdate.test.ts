import { expect, test } from 'bun:test';
import { startupAssets } from '~/utils/buildUpdate';

const page = new URL('https://ytp.example.test/ytptube/history');
const directory = new URL('https://ytp.example.test/ytptube/assets/');
const entry = '<script type="module" src="assets/entry.js"></script>';

function html(content: string, build = 'next') {
  return new window.DOMParser().parseFromString(
    `<base href="/ytptube/"><meta name="ytptube-build" content="${build}">${content}`,
    'text/html',
  );
}

test('resolves deployed startup files', () => {
  const document = html(`
    <link rel="modulepreload" href="/ytptube/assets/entry.js">
    <link rel="modulepreload" href="/ytptube/assets/player.js">
    <link rel="stylesheet" href="assets/entry.css">
    <link rel="preload" as="style" href="assets/history.css">
    <link rel="preload" as="font" href="fonts/body.woff2">
    ${entry}
  `);
  expect(startupAssets(document, page, directory, 'next').map((url) => url.pathname)).toEqual([
    '/ytptube/assets/entry.js',
    '/ytptube/assets/player.js',
    '/ytptube/assets/entry.css',
    '/ytptube/assets/history.css',
  ]);
});

test('requires matching build', () => {
  expect(() => startupAssets(html(entry, 'previous'), page, directory, 'next')).toThrow(
    'different build IDs',
  );
  expect(() => startupAssets(html(''), page, directory, 'next')).toThrow('no startup script');
});

test('rejects unrelated startup files', () => {
  for (const href of [
    'https://cdn.example.test/ytptube/assets/file.js',
    '/ytptube/assets-other/file.js',
    '/ytptube/assets/file.css',
    '',
  ]) {
    const document = html(`${entry}<link rel="modulepreload" href="${href}">`);
    expect(() => startupAssets(document, page, directory, 'next')).toThrow();
  }
});

test('allows Simple page assets', () => {
  const links = Array.from(
    { length: 65 },
    (_, index) => `<link rel="modulepreload" href="assets/chunk-${index}.js">`,
  ).join('');
  expect(startupAssets(html(`${entry}${links}`), page, directory, 'next')).toHaveLength(66);
});
