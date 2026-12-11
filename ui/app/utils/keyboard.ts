import type { KeyboardShortcutContext } from '~/types/video';

export const clampMediaTime = (media: HTMLMediaElement, nextTime: number) => {
  const duration =
    Number.isFinite(media.duration) && media.duration > 0 ? media.duration : Infinity;
  media.currentTime = Math.min(Math.max(nextTime, 0), duration);
};

const seek = (ctx: KeyboardShortcutContext, time: number) => {
  if (ctx.seek) ctx.seek(time);
  else clampMediaTime(ctx.video, time);
};

export const clampMediaVolume = (volume: number) => {
  if (!Number.isFinite(volume)) {
    return 1;
  }

  return Math.min(1, Math.max(0, volume));
};

export const hasModifierKey = (event: KeyboardEvent): boolean =>
  event.ctrlKey || event.metaKey || event.altKey;

export const playPause = (ctx: KeyboardShortcutContext) => {
  if (ctx.video.paused) {
    void ctx.video.play().catch(() => {});
  } else {
    ctx.video.pause();
  }
};

export const rewind = (ctx: KeyboardShortcutContext, seconds: number = 10) => {
  seek(ctx, (ctx.time ?? ctx.video.currentTime) - seconds);
};

export const forward = (ctx: KeyboardShortcutContext, seconds: number = 10) => {
  seek(ctx, (ctx.time ?? ctx.video.currentTime) + seconds);
};

export const mute = (ctx: KeyboardShortcutContext) => {
  ctx.video.muted = !ctx.video.muted;
};

export const changeVolume = (ctx: KeyboardShortcutContext, delta: number) => {
  const volume = clampMediaVolume(ctx.video.volume + delta);
  ctx.video.volume = volume;
  ctx.video.muted = volume <= 0;
};

export const changeSpeed = (ctx: KeyboardShortcutContext, delta: number) => {
  const speed = ctx.video.playbackRate;
  ctx.video.playbackRate = Math.max(0.25, Math.min(2, speed + delta));
};

export const frameStep = (
  ctx: KeyboardShortcutContext,
  direction: 'forward' | 'backward' = 'forward',
) => {
  if (!ctx.video.paused) {
    ctx.video.pause();
  }

  // Frame step by ~33ms (approximately 1 frame at 30fps, ~16.7ms at 60fps)
  const frameStep = 'forward' === direction ? 0.033 : -0.033;
  seek(ctx, (ctx.time ?? ctx.video.currentTime) + frameStep);
};

export const seekToPercent = (ctx: KeyboardShortcutContext, percent: number) => {
  seek(ctx, (percent / 100) * (ctx.duration ?? ctx.video.duration));
};

export const seekStart = (ctx: KeyboardShortcutContext) => {
  seek(ctx, 0);
};

export const seekEnd = (ctx: KeyboardShortcutContext) => {
  const duration = ctx.duration ?? ctx.video.duration;
  if (Number.isFinite(duration)) {
    seek(ctx, duration);
  }
};

export const seekBackward = (ctx: KeyboardShortcutContext, seconds: number = 5) => {
  rewind(ctx, seconds);
};

export const seekForward = (ctx: KeyboardShortcutContext, seconds: number = 5) => {
  forward(ctx, seconds);
};

export const fullscreen = (video: HTMLVideoElement) => {
  if (!document.fullscreenElement) {
    video.requestFullscreen().catch((err) => {
      console.error(`Error attempting to enable fullscreen: ${err.message}`);
    });
  } else {
    document.exitFullscreen();
  }
};

export const pictureInPicture = async (video: HTMLVideoElement) => {
  try {
    if (document.pictureInPictureElement) {
      await document.exitPictureInPicture();
    } else if (document.pictureInPictureEnabled) {
      await video.requestPictureInPicture();
    }
  } catch (error) {
    console.error(`Picture-in-Picture error: ${error}`);
  }
};

export const toggleCaptions = (video: HTMLVideoElement) => {
  const textTracks = video.textTracks;

  if (0 === textTracks.length) {
    return;
  }

  for (let i = 0; i < textTracks.length; i++) {
    const track = textTracks[i] as TextTrack | null;
    if (track && ('captions' === track.kind || 'subtitles' === track.kind)) {
      track.mode = 'showing' === track.mode ? 'hidden' : 'showing';
      break;
    }
  }
};

export const shouldHandleKeyboardShortcut = (event: KeyboardEvent): boolean => {
  if (event.defaultPrevented) return false;
  const target = event.target;
  return !(
    target instanceof window.Element &&
    target.closest(
      'input,textarea,select,button,a,[contenteditable=""],[contenteditable="true"],[role="menu"],[role="menuitem"],[role="listbox"],[role="combobox"],[data-player-help],[data-player-diagnostics],[data-player-overlay]',
    )
  );
};

export const modifierKey = (event: KeyboardEvent): boolean => hasModifierKey(event);
