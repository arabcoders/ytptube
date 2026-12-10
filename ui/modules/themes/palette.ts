export const modes = ['light', 'dark'] as const;
export type Mode = (typeof modes)[number];

export interface Palette {
  background: string;
  foreground: string;
  action: string;
  secondary: string;
  info: string;
  success: string;
  warning: string;
  error: string;
  surfaces?: { muted: string; panel: string; selected: string };
}

export interface Theme {
  id: string;
  name: string;
  light: Palette;
  dark: Palette;
}

const channels = (color: string) =>
  [1, 3, 5].map((offset) => parseInt(color.slice(offset, offset + 2), 16));

export function mix(from: string, to: string, amount: number) {
  const end = channels(to);
  return (
    '#' +
    channels(from)
      .map((value, index) =>
        Math.round(value + (end[index]! - value) * amount)
          .toString(16)
          .padStart(2, '0'),
      )
      .join('')
  );
}

function luminance(color: string) {
  const [r = 0, g = 0, b = 0] = channels(color).map((value) => {
    const channel = value / 255;
    return channel <= 0.04045 ? channel / 12.92 : ((channel + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

export function contrast(a: string, b: string) {
  const first = luminance(a);
  const second = luminance(b);
  return (Math.max(first, second) + 0.05) / (Math.min(first, second) + 0.05);
}

// Move only as far toward black or white as the contrast checks require.
function adjust(color: string, pole: string, passes: (candidate: string) => boolean) {
  for (let step = 0; step <= 100; step++) {
    const candidate = mix(color, pole, step / 100);
    if (passes(candidate)) return candidate;
  }
  throw new Error(`Cannot reach the contrast target for ${color}.`);
}

function readable(color: string, pole: string, surfaces: string[], ratio: number) {
  return adjust(color, pole, (candidate) =>
    surfaces.every((surface) => contrast(candidate, surface) >= ratio),
  );
}

export function resolvePalette(palette: Palette, mode: Mode) {
  const background = palette.background;
  const pole = mode === 'dark' ? '#ffffff' : '#000000';
  const paint = palette.foreground;
  const { muted, panel, selected } = palette.surfaces ?? {
    muted: mix(background, paint, 0.035),
    panel: mix(background, paint, 0.065),
    selected: mix(background, paint, 0.11),
  };
  const surfaces = [background, muted, panel, selected];
  const foreground = readable(paint, pole, surfaces, 7);
  // Nuxt UI uses a 15% fill on hovered soft buttons and a 75% fill on
  // hovered solid buttons. Check both uses of the same accent.
  const accent = (color: string) =>
    adjust(color, pole, (candidate) =>
      surfaces.every(
        (surface) =>
          contrast(candidate, mix(surface, candidate, 0.15)) >= 4.5 &&
          contrast(background, mix(surface, candidate, 0.75)) >= 4.5,
      ),
    );
  const action = accent(palette.action);
  const secondary = accent(palette.secondary);
  const success = accent(palette.success);
  const warning = accent(palette.warning);
  const error = accent(palette.error);
  let info = accent(palette.info);
  const reserved = [action, success, warning, error];
  if (reserved.includes(info)) {
    // Some source palettes use one shade for both warnings and information.
    // Status indicators need distinct colors.
    info =
      [secondary, accent('#467ff0'), accent('#36a899')].find(
        (color) => !reserved.includes(color),
      ) ?? info;
  }
  const ink = '#172b36';
  const cream = '#fff9e9';
  const mascot = (color: string) =>
    adjust(
      color,
      contrast(color, ink) < 3 ? '#ffffff' : '#000000',
      (candidate) => contrast(candidate, ink) >= 3 && contrast(candidate, cream) >= 3,
    );
  return {
    background,
    muted,
    panel,
    selected,
    foreground,
    'text-muted': readable(mix(paint, background, 0.22), pole, surfaces, 4.5),
    'text-dimmed': readable(mix(paint, background, 0.35), pole, surfaces, 4.5),
    border: readable(mix(background, paint, 0.48), pole, surfaces, 3),
    'border-subtle': mix(background, paint, 0.23),
    'border-strong': readable(mix(background, paint, 0.62), pole, surfaces, 3),
    action,
    warning,
    secondary,
    info,
    success,
    error,
    'mascot-headphones': mascot(action),
    'mascot-glow': mascot(warning),
  };
}
