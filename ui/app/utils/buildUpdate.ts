const STARTUP_FILES =
  'script[type="module"][src], link[rel="modulepreload"], link[rel="stylesheet"], link[rel="preload"][as="style"]';

export async function fetchBuildId(directory: URL, signal: AbortSignal): Promise<string> {
  const url = new URL('builds/latest.json', directory);
  url.searchParams.set('t', String(Date.now()));
  const response = await fetch(url, { cache: 'no-store', redirect: 'error', signal });
  if (!response.ok) {
    throw new Error('Could not read the build manifest.');
  }

  const manifest: unknown = await response.json();
  if (
    !manifest ||
    typeof manifest !== 'object' ||
    !('id' in manifest) ||
    typeof manifest.id !== 'string' ||
    !manifest.id
  ) {
    throw new Error('Invalid build manifest.');
  }
  return manifest.id;
}

export function startupAssets(html: Document, page: URL, directory: URL, build: string): URL[] {
  if (html.querySelector('meta[name="ytptube-build"]')?.getAttribute('content') !== build) {
    throw new Error('The page and manifest have different build IDs.');
  }
  if (!html.querySelector('script[type="module"][src]')) {
    throw new Error('The page has no startup script.');
  }

  const base = new URL(html.querySelector('base[href]')?.getAttribute('href') || page.href, page);
  const assets = new Map<string, URL>();
  for (const element of html.querySelectorAll(STARTUP_FILES)) {
    const extension = element.matches('script, link[rel="modulepreload"]') ? '.js' : '.css';
    const reference = element.getAttribute('src') ?? element.getAttribute('href');
    if (!reference) {
      throw new Error('The page lists a startup file with no URL.');
    }
    const asset = new URL(reference, base);
    asset.hash = '';
    if (!asset.href.startsWith(directory.href) || !asset.pathname.endsWith(extension)) {
      throw new Error('Invalid startup file.');
    }
    assets.set(asset.href, asset);
  }
  if (assets.size > 128) {
    throw new Error('The page lists too many startup files.');
  }
  return [...assets.values()];
}

export async function warmBuild(page: URL, directory: URL, build: string, signal: AbortSignal) {
  const response = await fetch(page, {
    cache: 'no-store',
    headers: { Accept: 'text/html' },
    redirect: 'error',
    signal,
  });
  if (!response.ok || !response.headers.get('content-type')?.startsWith('text/html')) {
    throw new Error('Could not download the new page.');
  }

  const html = new DOMParser().parseFromString(await response.text(), 'text/html');
  const assets = startupAssets(html, page, directory, build);
  await Promise.all(
    assets.map(async (asset) => {
      const file = await fetch(asset, { redirect: 'error', signal });
      const type = file.headers.get('content-type') ?? '';
      const validType = asset.pathname.endsWith('.js')
        ? /^(text|application)\/javascript\b/.test(type)
        : type.startsWith('text/css');
      if (!file.ok || !validType) {
        throw new Error('Could not download a startup file.');
      }
      await file.body?.pipeTo(new WritableStream(), { signal });
    }),
  );
}
