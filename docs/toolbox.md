# Custom Toolbox tools

Each Toolbox job runs a saved command on one file.

> [!IMPORTANT]
> Enable [authentication](authentication.md) and sign in to manage tools. With authentication disabled,
> you can still run shipped and previously saved tools.
>
> Commands run with YTPTube's permissions and inherit its environment. Only save definitions you
> trust. Keep scripts and executables out of directories untrusted users can write to.

## Extract the first audio track

The Docker image includes FFmpeg. On a native install, add FFmpeg to YTPTube's `PATH` or use its full path.

1. Open **Configuration > Toolbox** and select **Add**.
2. Set **Name** to `Extract FLAC` and **Key** to `tool.extract.flac`.
3. Set **Output extension** to `.flac` and **Executable** to `ffmpeg`.
4. Under **Args**, add one row per argument: `-i`, `{input}`, `-map`, `0:a:0`, `-c:a`, `flac`, `{output}`.
5. Select **Save**.
6. In **Files** or **History**, select **Toolbox** from the file's action menu.
7. Select **Extract FLAC** under **Operation** and select **Start**.

Open **Tools > Jobs** to download the **Result** or open its folder with **Files**.
Use **Cancel** to stop a queued or running job.
The output goes next to the source. For example, `Interview.mp4` can produce `Interview.tool-2.flac`.

## Tool settings

### Command

**Executable** accepts a name on YTPTube's `PATH`, an absolute path, or a `./` path relative to `YTP_CONFIG_PATH`.

Toolbox passes **Args** without a shell. It does not expand `$VARIABLE` or interpret pipes and redirects.
Put each placeholder, such as `{input}` or `{param.COMPRESSION}`, in its own row.

### Environment variables and parameters

**Environment variables** are fixed text values. **Parameters** have defaults that you can override per job.
Use a fractional default for decimal numbers. For **Choices**, add the choices and select a default.
Toolbox also passes parameters as environment variables, with Boolean values as `true` or `false`.
Use distinct names and avoid these reserved variables:

- `TB_IN`: Absolute path to the source file, also available as `{input}`.
- `TB_OUT`: Absolute path for the output, also available as `{output}`. Unset with **No managed output**.
- `TB_CONTEXT`: Path to [download context](#download-context).
- `TB_DOWNLOAD_ID`: History ID, if the record exists.
- `TB_PRESET`: Preset name, if the record has one.

Toolbox saves parameter values and stderr with the job. Keep secrets out of both.

Toolbox appends the package directory for YTPTube's Python version to the command's `PYTHONPATH` if the directory exists.
To replace that path or opt out, set `PYTHONPATH` under the tool's **Environment variables**. An empty value opts out.

### Output files

Write managed output to `TB_OUT`. Toolbox moves it to its final location after the command succeeds.
If the command writes its own files or produces no file, select **No managed output**.

Enable **Allow overwriting the source** to offer **Overwrite source** when starting a job.
If the job overwrites the source with a different extension, Toolbox updates matching History entries.

### Download context

`TB_CONTEXT` is the absolute path to a temporary JSON file. Toolbox writes it at job start and removes it after the job.

`record` holds the full saved History row for a job started from **History** or an after-download action.
It is `null` if the job has no record ID or the row is missing. Keep the context out of logs. It can contain cookies.

`sidecars` lists current related files, such as subtitles. Each path is relative to the source file's directory.

```json
{
  "record": {
    "id": "download-123",
    "type": "done",
    "url": "https://example.com/video",
    "created_at": "2026-12-05T12:00:00+00:00",
    "data": { "title": "Interview", "preset": "captions", "filename": "Interview.mp4" }
  },
  "sidecars": {
    "subtitle": [{ "file": "Interview.es.srt", "lang": "es", "name": "SRT (1) - es" }]
  }
}
```

## Examples

### Configurable FLAC compression

Add a **Number** parameter named `COMPRESSION` with default `5`, minimum `0`, and maximum `12`.
Before `{output}`, add two argument rows: `-compression_level` and `{param.COMPRESSION}`.

### FFmpeg progress

Add `-progress` and `pipe:1` before `-i`, one argument per row.
Toolbox shows a percentage when FFmpeg reports progress and the source duration is available.

### Shell wrapper

On Linux, macOS, or in the container, save this as `extract-flac.sh` under `YTP_CONFIG_PATH`.
The default is `/config` in Docker. See [native paths](native-builds.md#files-and-settings) for desktop installs.

```sh
#!/bin/sh
set -eu

exec ffmpeg -nostdin -hide_banner -loglevel error -n \
  -i "$TB_IN" -map "0:a:${AUDIO_TRACK}" -c:a flac \
  -compression_level "$COMPRESSION" "$TB_OUT"
```

Run `chmod +x extract-flac.sh` in that directory. Set **Executable** to `./extract-flac.sh` and clear **Args**.
Add the `AUDIO_TRACK` environment variable with value `0` for the first audio track or `1` for the second.
Keep the `COMPRESSION` parameter from the [compression example](#configurable-flac-compression).
`exec` lets Toolbox stop FFmpeg when you cancel the job.

### Generate subtitles with Faster Whisper

On Docker, add `faster-whisper` on its own line in `/config/pip.txt`, then restart YTPTube.
Or set `YTP_PIP_PACKAGES=faster-whisper` in the container environment and recreate the container.
If `YTP_PIP_PACKAGES` already lists packages, append `faster-whisper` with a space.
Save the script below as `/config/whisper/subtitles.py`.

On a native install, install [FFmpeg](native-builds.md#required-programs). The script uses it to decode the first audio track.
Run `python -m venv .venv` in the directory where you will save the script.
Use that environment's Python to run `-m pip install faster-whisper`.

Create a custom tool with these settings:

| Setting           | Value                                                                                                           |
| ----------------- | --------------------------------------------------------------------------------------------------------------- |
| Name              | `Whisper subtitles`                                                                                             |
| Key               | `tool.whisper.subtitles`                                                                                        |
| Executable        | `python` in Docker. On a native install, use the full path to `.venv/bin/python` or `.venv\Scripts\python.exe`. |
| Args              | One row with the absolute path to `subtitles.py`.                                                               |
| No managed output | On                                                                                                              |
| `LANGUAGE`        | **Choices**, default `auto`. Add `auto` and the languages you use, such as `en`, `es`, or `ar`.                 |
| `TASK`            | **Choices**: `transcribe` (default) or `translate`.                                                             |
| `ON_EXISTS`       | **Choices**: `replace` (default) or `keep`.                                                                     |

Set `LANGUAGE` to the language spoken in the file, or use `auto` to detect it. `transcribe` keeps the spoken language.
`translate` writes English subtitles. If you use a separate Python environment, set `PYTHONPATH` to an empty value
under the tool's **Environment variables** so it uses its own packages.

```python
import os
import subprocess
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile


def srt_time(seconds):
    total = round(seconds * 1000)
    minutes, milliseconds = divmod(total, 60_000)
    hours, minutes = divmod(minutes, 60)
    seconds, milliseconds = divmod(milliseconds, 1000)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d},{milliseconds:03d}"


def keep_existing(output, on_exists):
    if on_exists == "keep" and os.path.lexists(output):
        print(f"Kept {output.name}", file=sys.stderr)
        return True
    return False


def main():
    source = Path(os.environ["TB_IN"])
    language = os.environ.get("LANGUAGE", "auto")
    task = os.environ.get("TASK", "transcribe")
    on_exists = os.environ.get("ON_EXISTS", "replace")
    if on_exists not in ("replace", "keep"):
        sys.exit("ON_EXISTS must be 'replace' or 'keep'.")

    subtitle_language = "en" if task == "translate" else language
    output = None
    if subtitle_language != "auto":
        output = source.with_suffix(f".whisper.{subtitle_language}.srt")
        if keep_existing(output, on_exists):
            return

    import numpy as np
    from faster_whisper import WhisperModel

    audio = subprocess.run(
        ["ffmpeg", "-nostdin", "-loglevel", "error", "-i", str(source),
         "-map", "0:a:0", "-ac", "1", "-ar", "16000", "-f", "f32le", "pipe:1"],
        stdout=subprocess.PIPE,
        check=True,
    ).stdout

    model_dir = Path(__file__).resolve().parent / "models"
    model = WhisperModel("small", device="cpu", compute_type="int8", download_root=str(model_dir))
    segments, info = model.transcribe(
        np.frombuffer(audio, dtype="<f4"),
        language=None if language == "auto" else language,
        task=task,
    )

    if output is None:
        output = source.with_suffix(f".whisper.{info.language}.srt")
    if keep_existing(output, on_exists):
        return

    cues = []
    for segment in segments:
        text = segment.text.strip()
        if text:
            cues.append(
                f"{len(cues) + 1}\n"
                f"{srt_time(segment.start)} --> {srt_time(segment.end)}\n{text}\n"
            )

    if not cues:
        print("No speech found. No subtitle file written.", file=sys.stderr)
        return

    subtitles = "\n".join(cues)
    if on_exists == "keep":
        try:
            file = output.open("x", encoding="utf-8", newline="\n")
        except FileExistsError:
            print(f"Kept {output.name}", file=sys.stderr)
            return
        try:
            with file:
                file.write(subtitles)
        except OSError:
            output.unlink(missing_ok=True)
            raise
    else:
        file = NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="\n",
            dir=source.parent,
            prefix=".whisper-",
            suffix=".tmp",
            delete=False,
        )
        temporary = Path(file.name)
        try:
            with file:
                file.write(subtitles)
            temporary.replace(output)
        finally:
            temporary.unlink(missing_ok=True)

    print(f"Wrote {output.name}", file=sys.stderr)


if __name__ == "__main__":
    main()
```

The first run that needs Whisper downloads the `small` model into `models/` beside the script. Audio stays on the server.
The script writes a subtitle file such as `Interview.whisper.es.srt`. Choose `keep` to preserve an existing
file with that name, or `replace` to update it after transcription succeeds. Neither choice touches other subtitle files.
With `keep`, the script checks a selected language or English translation before it starts FFmpeg or Whisper.
For automatic transcription, it detects the language before checking the target.
If Whisper finds no speech, the script leaves existing subtitles in place.

Run the tool from **Files** or **History** first. To run it automatically, add **Whisper subtitles** under the
preset's **Actions > After download** and choose its parameters there.

## Copy and share tools

Select **Add > Import from existing** to copy a saved or shipped tool. Enter a name and a unique key
for the copy before saving.

To share a custom tool, select **Actions > Export**. On the other instance, paste the export into **Import string**
under **Add**, select **Import**, then save. Import requires a valid key and preserves it so presets can find the tool.
Remove any secrets from the export before sharing it. It includes fixed environment values.

## Troubleshooting

- **Tool unavailable:** Check the executable name or path on the YTPTube server. For scripts, check that the
  file is executable and that its interpreter is installed.
- **Job failed:** Open **Log details** in the job. If the tool uses a managed output, make sure it writes to `TB_OUT`.
