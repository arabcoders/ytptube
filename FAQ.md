# Environment variables

Certain configuration values can be set via environment variables, using the `-e` parameter on the docker command line, 
or the `environment:` section in `compose.yaml` file.

The [`compose.yaml`](compose.yaml) file provides the standard container configuration. Use the reference below for
additional application settings.

> [!NOTE]
>
> Most environment variables are shared between native and container deployments, but some default values differ for 
> native builds. See [Native builds](docs/native-builds.md#files-and-settings) for the native-specific defaults.


<details>
<summary>Click to expand all environment variables</summary>

| Environment Variable            | Description                                                            | Default               |
| ------------------------------- | ---------------------------------------------------------------------- | --------------------- |
| TZ                              | The timezone to use for the application                                | `(not_set)`           |
| YTP_OUTPUT_TEMPLATE             | The template for the filenames of the downloaded videos                | `%(title)s.%(ext)s`   |
| YTP_FILENAME_TRIM               | Remove overlong filename content from `start`, `middle`, or `end`      | `(empty)`             |
| YTP_FILENAME_TRIM_REGEXES       | JSON array of regexes matching filename content that must be kept      | `[]`                  |
| YTP_DEFAULT_PRESET              | The default preset to use for the download                             | `default`             |
| YTP_INSTANCE_TITLE              | The title of the instance                                              | `(not_set)`           |
| YTP_FILE_LOGGING                | Whether to log to file                                                 | `true`                |
| YTP_DOWNLOAD_PATH               | Path to where the downloads will be saved                              | `/downloads`          |
| YTP_MAX_WORKERS                 | The maximum number of workers to use for downloading                   | `20`                  |
| YTP_MAX_WORKERS_PER_EXTRACTOR   | The maximum number of concurrent downloads per extractor               | `2`                   |
| YTP_MONITOR_ENABLED             | Enable app resource monitoring                                         | `false`               |
| YTP_MONITOR_INTERVAL            | Sampling interval in seconds for resource monitoring                   | `30`                  |
| YTP_MONITOR_RETENTION_HOURS     | How many hours to retain raw monitor samples in the stats database     | `24`                  |
| YTP_DISABLE_AUTH                | Disable application authentication                                     | `false`               |
| YTP_AUTH_SESSION_DAYS           | Number of days before browser sessions expire (minimum `1`)            | `30`                  |
| YTP_CORS_ORIGINS                | Comma-separated exact origins, or `*` for non-cookie clients           | `*`                   |
| YTP_TRUSTED_PROXIES             | Comma-separated proxy IP addresses and/or CIDRs trusted for XFF        | `(empty)`             |
| YTP_CONSOLE_ENABLED             | Whether to enable the console                                          | `false`               |
| YTP_REMOVE_FILES                | Remove the actual file when clicking the remove button                 | `false`               |
| YTP_CONFIG_PATH                 | Path to where the config files will be stored.                         | `/config`             |
| YTP_TEMP_PATH                   | Path to where tmp files are stored.                                    | `/tmp`                |
| YTP_TEMP_MAX_AGE                | Days to keep temp files for downloads no longer in Queue or History.   | `0`                   |
| YTP_HOST                        | Which IP address to bind to                                            | `0.0.0.0`             |
| YTP_PORT                        | Which port to bind to                                                  | `8081`                |
| YTP_MAX_REQUEST_SIZE            | Maximum HTTP request body size in MiB. Minimum is `1`                  | `5`                   |
| YTP_LOG_LEVEL                   | Log level                                                              | `info`                |
| YTP_STREAMER_VCODEC             | The video encoding codec, default to GPU and fallback to software      | `""`                  |
| YTP_STREAMER_ACODEC             | The audio codec to use for in-browser streaming                        | `aac`                 |
| YTP_VAAPI_DEVICE                | The VAAPI device to use for hardware acceleration.                     | `/dev/dri/renderD128` |
| YTP_ACCESS_LOG                  | Whether to log access to the web server                                | `true`                |
| YTP_DEBUG                       | Whether to turn on debug mode                                          | `false`               |
| YTP_DEBUGPY_PORT                | The port to use for the debugpy debugger                               | `5678`                |
| YTP_DEBUGPY_HOST                | The host to use for the debugpy debugger                               | `0.0.0.0`             |
| YTP_EXTRACT_INFO_TIMEOUT        | The timeout for extracting video information                           | `70`                  |
| YTP_EXTRACT_INFO_KEEP_ALIVE     | Reuse workers to load playlists faster. Uses more memory when idle.    | `false`               |
| YTP_PIP_PACKAGES                | A space separated list of pip packages to install                      | `(not_set)`           |
| YTP_PIP_IGNORE_UPDATES          | Do not update the custom pip packages                                  | `false`               |
| YTP_PYTHON_PATH                 | Extra python library directory                                         | `(not_set)`           |
| YTP_PICTURES_BACKENDS           | A comma separated list of picture URLs to use                          | `(default)`           |
| YTP_BROWSER_CONTROL_ENABLED     | Whether to enable the file browser actions                             | `false`               |
| YTP_BGUTIL_ENABLED              | Whether to run the bundled PO-token provider                           | `true`                |
| YTP_YTDLP_AUTO_UPDATE           | Whether to enable the auto update for yt-dlp                           | `true`                |
| YTP_YTDLP_DEBUG                 | Whether to turn debug logging for the internal `yt-dlp` package        | `false`               |
| YTP_YTDLP_VERSION               | [yt-dlp version or GitHub branch](#install-specific-yt-dlp-version)    | `(not_set)`           |
| YTP_BROWSER_URL                 | Remote browser endpoint for the browser extractor                      | `(not_set)`           |
| YTP_FLARESOLVERR_URL            | FlareSolverr or Trawl endpoint URL.                                    | `(not_set)`           |
| YTP_FLARESOLVERR_MAX_TIMEOUT    | Max FlareSolverr/Trawl challenge timeout in seconds                    | `120`                 |
| YTP_FLARESOLVERR_CLIENT_TIMEOUT | HTTP client timeout (seconds) when calling FlareSolverr/Trawl          | `120`                 |
| YTP_FLARESOLVERR_CACHE_TTL      | The cache TTL (in seconds) for FlareSolverr/Trawl solutions            | `600`                 |
| YTP_BASE_PATH                   | Set this if you are serving YTPTube from sub-folder                    | `/`                   |
| YTP_PREVENT_LIVE_PREMIERE       | Prevents the initial YouTube premiere stream from being downloaded     | `true`                |
| YTP_QUEUE_DISPLAY_LIMIT         | Max queued downloads returned to the UI. `0` = unlimited               | `100`                 |
| YTP_LIVE_PREMIERE_BUFFER        | buffer time in minutes to add to video duration                        | `5`                   |
| YTP_TASKS_HANDLER_TIMER         | The cron expression for the tasks handler timer                        | `15 */1 * * *`        |
| YTP_TEMP_DISABLED               | Disable temp files handling.                                           | `false`               |
| YTP_RETRY                       | Number of additional attempts for retryable download failures.         | `0`                   |
| YTP_RETRY_DELAY                 | Default wait in seconds after a failure. `0` adds no delay.            | `0`                   |
| YTP_RETRY_FRESH                 | Use a fresh download on the final retry attempt.                       | `false`               |
| YTP_SIMPLE_MODE                 | Use simple mode by default. Use WebUI Settings or `/?simple=1` change. | `false`               |
| YTP_STATIC_UI_PATH              | Path to custom static UI files.                                        | `(not_set)`           |
| YTP_AUTO_CLEAR_HISTORY_DAYS     | Days to keep completed entries. `0` disables cleanup.                  | `0`                   |
| YTP_DEFAULT_PAGINATION          | The default number of items per page for history.                      | `50`                  |
| YTP_TASK_HANDLER_RANDOM_DELAY   | The maximum random delay in seconds before starting a task handler.    | `60`                  |
| YTP_IGNORE_ARCHIVED_ITEMS       | Don't report archived items in the download history.                   | `false`               |
| YTP_CHECK_FOR_UPDATES           | Whether to check for application updates.                              | `true`                |
| YTP_EXTRACT_INFO_CONCURRENCY    | The number of concurrent extract info operations.                      | `4`                   |
| YTP_THUMB_CONCURRENCY           | The number of concurrent ffmpeg thumbnail generations allowed.         | `2`                   |
| YTP_THUMB_GENERATE              | Enable ffmpeg thumbnail generation when no local thumbnail exists.     | `true`                |
| YTP_THUMB_SIDECAR               | Save generated thumbnails next to media instead of temp cache.         | `false`               |
</details>

### Temporary folders

Cancelling a download keeps partial files for retries.

`YTP_TEMP_MAX_AGE` controls when YTPTube deletes temporary files:

* `0` (default): Delete temporary files when a download finishes or you remove it from History. Ignore file age.
* `-1`: Keep temporary files even after a download finishes or you remove it from History.
* `1` or more: Same as with `0` with but also enable automatic cleanup of temporary files that are older than the 
  specified number of days, and no longer in Queue or History.

## How do I limit concurrent downloads?

Set **Max concurrent downloads** on a preset. Use `0` or leave it blank for no preset cap.

`YTP_MAX_WORKERS_FOR_<EXTRACTOR_NAME>` is deprecated and will be removed in future undetermined version, please migrate 
to using **max concurrent downloads** field in preset add/edit form.

## How do I retry downloads for specific errors?

Open **Configuration > Retry Rules > Global retry defaults** and set **Maximum retries**. The default, `0`, disables all automatic retries.
The **HTTP errors** rule matches status codes `403`, `410`, `416`, and `522`. A separate rule matches `bytes read`.

Enter part of the error message in **Error pattern** or turn on **Regular expression**. Both ignore case.
Leave **Extractor** blank for all sites or enter a yt-dlp extractor key to limit the rule to one site.

For example, set **Maximum retries** to `3` and add a rule for `HTTP Error 503` with delays of `60, 300, 900` seconds.
YTPTube waits 1 minute after the first failure, 5 minutes after the second, then 15 minutes after each later failure.
Leave the delays blank to use the global delay. A delay of `0` allows a retry at the next check.

Each rule can override the global retry limit and whether the last retry starts from scratch.
Set the limit to `0` on a rule to disable retries for matching errors.

YTPTube checks failed non-live downloads once a minute. **History** shows the earliest retry time. The wait survives restarts.
Changing the rule or error does not reset the count. You can retry immediately from **History** without using an automatic attempt.

## Which retry rule applies if several match?

The highest priority wins. Ties use the longest delay for that retry, then the lowest rule ID.
In **Retry Rules**, select **Test** and enter the error and retry number. The first retry is `1`.
To test one pattern, select **Test pattern** in the editor. Enter a sample error and select **Test**.
You can edit the pattern in the test window. Neither test starts a download.

## How do I use a different preset for one retry?

In **Conditions**, select the retry rule, set the filter to `retry_attempt = 2` and choose a preset.
YTPTube uses that preset for metadata and download on the second automatic retry only.
You can also filter by `retry_limit`, `retry_error` and `retry_rule`.
The filter test uses your sample values without fetching the URL.

Linked conditions run only on automatic retries for the selected rules. YTPTube checks higher-priority conditions first.
Cookies set on the condition override the preset’s cookies. Ordinary conditions can still skip a download.

Before deleting a rule, remove or replace it in each linked condition.
Removing the last rule from a condition makes it an ordinary condition.

## What happens to my retry settings on upgrade?

Back up the database and configuration together. To roll back, restore both with the previous release.
YTPTube imports `[downloads.retry_errors]` from `config.toml` once, then renames it to `[downloads.retry_errors_backup]`.
If YTPTube cannot rename the section, it keeps the file unchanged and skips the import on later starts.
If the import fails, correct the reported field and restart. After import, edit the rules in **Retry Rules**.

`YTP_RETRY`, `YTP_RETRY_DELAY` and `YTP_RETRY_FRESH` override their respective defaults and lock those fields in the UI.
Remove the variable and restart to use the saved value again.

## How do I run Toolbox tools after a download?

Edit preset settings. Under **Actions > After download**, add the tools you want to run.
Drag the rows to reorder them, or focus a row's reorder button and press the Up or Down arrow key. Save the preset.

Toolbox runs the actions in order on the completed file. It uses the preset selected when the download starts.

Toolbox saves any managed output separately. Open **Tools > Jobs** for progress and results.

If you move a preset to another installation, import its [custom tools](docs/toolbox.md#copy-and-share-tools) first.
The preset uses each tool’s key to find it. If a tool is missing, choose a replacement or skip the action before saving.

# Filename trimming

## How do I prevent downloads from failing because the filename is too long?

Set `YTP_FILENAME_TRIM` to choose which part of an overlong filename can be removed:

- `end` trims unprotected content from the end.
- `start` trims unprotected content from the beginning.
- `middle` trims unprotected content from the center.
- An empty value disables trimming (default).

## How do I prevent important parts of a filename from being trimmed?

Set `YTP_FILENAME_TRIM_REGEXES` to a JSON array of regular expressions. Every matched part of the filename is retained.
For example, this protects leading digits and every non-nested bracketed section:

```yaml
YTP_FILENAME_TRIM: end
YTP_FILENAME_TRIM_REGEXES: '["^\\d+", "\\[[^][]*\\]"]'
```

With these settings, an overlong filename such as:

```text
260812 very long title that continues for hundreds of characters [youtube-random-id].mkv
```

can be shortened to:

```text
260812 very long title that cont [youtube-random-id].mkv
```

# Appearance

Open **Appearance** in the toolbar or in **Settings** to choose a theme. Hover over a theme or highlight it with the arrow keys to preview it. Select it to keep it.

**Color mode** controls whether the theme uses its light or dark colors. Choose **System** to follow your device. Choose **YTPTube (default)** to restore the original palette. Your browser saves the theme and color mode separately.

# Browser extensions & bookmarklets

## Simple bookmarklet

```javascript
javascript:(() => { const url = "https://ytp.example.org"; const preset = "default"; const apiKey = "ytp_..."; const mUrl = new URL(url);mUrl.pathname="/api/history/add";mUrl.searchParams.set("url",document.location.href);mUrl.searchParams.set("preset",preset);fetch(mUrl,{method: "GET",headers:{Authorization:`Bearer ${apiKey}`}}).then(j => j.json()).then(json =>alert(json.message)).catch(err =>alert(err)); })()
```

Set `url`, `preset`, and `apiKey` for your YTPTube instance. Create the API key from the account menu.

> [!NOTE]
> The bookmarklet should be served from https page, otherwise, some browsers will block the request. for mixed content.

## Browser stores

- For Firefox desktop and Android via [Firefox Store](https://addons.mozilla.org/en-US/firefox/addon/ytptube-extension/)
- For Chrome/Chromium Browsers via [Chrome Store](https://chromewebstore.google.com/detail/ytptube-extension/kiepfnpeflemfokokgjiaelddchglfil)

## iOS Shortcuts

You can download [Add To YTPTube](https://www.icloud.com/shortcuts/d69215cb46944cb99197c64c1a277fa3) shortcut and use it
to send links to your YTPTube instance. You have to edit the shortcut and replace the following:

- `https://ytp.example.com` with your YTPTube instance URL.
- `api_key` with your API key generated via `Account -> Create key`. Leave it empty when authentication is disabled.

This shortcut lets you select a preset from your instance. You can add presets for websites that need cookies and use
those presets to download directly from your iOS device.

### Save to media

This shortcut [Save To Media](https://www.icloud.com/shortcuts/30cff5a4f55548a6ba8481a6b3331fd2) will attempt to download
pre-merged format directly to your iOS device. It doesn't always work as many websites don't offer pre-merged formats.

If it going to work you will get prompted with `Download: title?` and can confirm to start the download. or notification
that the download could not be started because the pre-merged format is not available.

# Authentication

Server installations require a local account by default. Open the account menu, select **Create key**, enter a name, 
and copy the key when it appears. The key is shown once.

Send API keys in the `Authorization: Bearer ytp_...` header.

The `?apikey=ytp_...` query parameter is available for clients that cannot set headers, but URLs can appear in browser 
history and proxy logs.

Use `YTP_DISABLE_AUTH=true` only when a trusted reverse proxy controls access. `YTP_CORS_ORIGINS` accepts a
comma-separated origin allowlist. Set it to `*` for clients that send an API key without cookies.

When YTPTube is behind a reverse proxy, session details use the transport peer address by default. To record the
actual client address from `X-Forwarded-For`, set `YTP_TRUSTED_PROXIES` to the proxy's exact IP address or CIDR (for
example, `10.0.0.10,10.0.0.0/24`).

## Authentication

Configure local, OIDC, and trusted reverse-proxy authentication with the [Authentication guide](docs/authentication.md).
When OIDC is configured, select **SSO** on the login page to sign in through your identity provider.
External authentication requires an existing local account, and local login remains available as a fallback.

## How do I reset a forgotten password?

You need shell access to the machine running YTPTube. Replace `USERNAME` with the account username.

Assuming your YTPTube container is called `ytptube`, run:

```bash
docker exec -ti -w /app ytptube python -m app.scripts.reset_password --username USERNAME
```

For Podman, replace `docker` with `podman` in the command above.

A successful password reset invalidates the related user's sessions.

# Security recommendations

**Do not expose YTPTube to an untrusted network without authentication.**

### Without auth, anyone who can reach the API can:

- Download arbitrary content through your IP and server.
- Delete or modify your downloaded files and database.
- Run arbitrary `yt-dlp` options, including `--exec`, which executes shell commands inside the container.

The `cli options` field passes options to `yt-dlp`. Options such as `--exec` can run commands on the host or 
inside the container.

**If you expose YTPTube to untrusted networks**, do one of the following:

1. **Enable authentication**.
2. **Put it behind a reverse proxy** with its own authentication layer (see [Run behind reverse proxy](#run-behind-reverse-proxy)).
3. **Keep it on a private network** with no public exposure.

# I cant download anything

If you are receiving errors like:
- "OSError: [Errno 5] I/O error"
- "OSError: [Errno 18] Cross-device link: '/tmp/random_id/name.webm' -> '/downloads/name.webm'
- "Operation not permitted: '/downloads/name.webm'

This indicates an error with the container mounts. Use the paths in the root [`compose.yaml`](compose.yaml), then create
the necessary directories and start the stack:

```bash
mkdir -p ./config && mkdir -p ./downloads/{tmp,files} && docker compose up -d
```

Reference: [Issue #363](https://github.com/arabcoders/ytptube/issues/363)

# I want to use link with playlist but only download the video not all the videos in the playlist?

You can do it in 3 different ways:

1. use the `--no-playlist` option in the `CLI options` field in the download form.

2. create custom field using type bool and set the field as `--no-playlist` or use the following import string

<details>
<summary>import as custom field</summary>

```text
eyJuYW1lIjoiTm8gcGxheWxpc3QiLCJkZXNjcmlwdGlvbiI6ImRvIG5vdCBwcm9jZXNzIHBsYXlsaXN0IiwiZmllbGQiOiItLW5vLXBsYXlsaXN0Iiwia2luZCI6ImJvb2wiLCJpY29uIjoiaS1sdWNpZGUtbGlzdC12aWRlbyIsIm9yZGVyIjoxLCJleHRyYXMiOnt9LCJfdHlwZSI6ImRsX2ZpZWxkIiwiX3ZlcnNpb24iOiIxLjAifQ
```

</details>

3. Create a preset, and in the `CLI options` field set `--no-playlist`. Then select the preset, or use the following import string:

<details>
<summary>import as preset</summary>

```text
eyJuYW1lIjoibm9fcGxheWxpc3QiLCJjbGkiOiItLW5vLXBsYXlsaXN0IiwiX3R5cGUiOiJwcmVzZXQiLCJfdmVyc2lvbiI6IjIuNiJ9
```
</details>

# Install specific yt-dlp version?

With `YTP_YTDLP_AUTO_UPDATE=true` (the default), set `YTP_YTDLP_VERSION` to a release such as `2025.07.21`, `nightly`, 
or `master`. Leave it unset for the latest stable release. To use a GitHub branch, tag, or commit, use `owner/repo@ref`. 


> [!IMPORTANT]
> Only select a repository you trust. YTPTube WILL run the code from the selected repository.

For example, this selects the `feat/youtube/sabr` branch of a fork:

```env
YTP_YTDLP_VERSION=coletdjnz/yt-dlp-dev@feat/youtube/sabr
```

Recreate the container to apply environment changes. YTPTube checks the selected branch for new commits.
To stay on one revision, replace the branch name with the full commit SHA.

# Custom output template placeholders

YTPTube supports custom `ytp_*` placeholders in `yt-dlp` output template via the following syntax `%(ytp_*:<args>)s`.

## Currently available extra placeholders are:

- `ytp_random`: random mixed letters and digits,
  - `N` A number is required to specify the length of the random string, for example `%(ytp_random:8)s` will generate a random string of 8 characters. 
  - if the args followed by `:s` it will generate random letters only, if followed by `:d` it will generate random digits only.

## Examples of the custom placeholders in action:

- Template: `%(title)s [%(ytp_random:8)s].%(ext)s`
  - Example result: `My Video [A7k2Pq9Z].mp4`
- Template: `%(uploader)s/%(ytp_random:6:d)s - %(title)s.%(ext)s`
  - Example result: `MyChannel/483920 - My Video.mp4`
- Template: `%(playlist)s/%(ytp_random:10:s)s/%(title)s.%(ext)s`
  - Example result: `Favorites/QwErTyUiOp/My Video.mp4`

> [!NOTE]
> `%(ytp_` placeholders are a YTPTube extension and not available via console or directly via yt-dlp.

# Which YouTube URLs can a Task monitor through RSS?

Use a channel ID URL such as `https://www.youtube.com/channel/UCuAXFkgsw1L7xaCfnd5JJOw` for the full channel feed.
To monitor one tab, append `/videos`, `/shorts`, or `/streams`. If the URL uses an `@handle`, select **Convert URL**
in the Task form. The conversion keeps the tab.

If YouTube returns HTTP 404 for a tab feed, the handler reports the error and queues no items.

Both `/playlist?list=...` and `/watch?v=...&list=...` monitor the playlist.
The RSS handler ignores watch links without a `list` parameter.

The handler checks existing and new Tasks hourly by default, independently of each Task's timer.
The Task must be enabled, have **Enable Handler** on, and use a download archive.
To run a Task only on its own timer, turn off **Enable Handler**.

# How can I monitor sites without RSS feeds?

See [Generic Task Definitions](docs/task-definitions.md) for complete documentation on how to create a generic task 
definition for sites.

# How to generate POT tokens?

The container includes the [bgutil-ytdlp-pot-provider](https://github.com/Brainicism/bgutil-ytdlp-pot-provider) server
and extractor. They are enabled by default, and yt-dlp finds the server automatically. No Preset options or additional
container are required.

Set `YTP_BGUTIL_ENABLED=false` on the YTPTube container to disable the bundled server. Then to use the external POT 
server create a Preset and add this to its `CLI options` field:

```bash
--extractor-args "youtubepot-bgutilhttp:base_url=http://[YOUR_BGUTIL_PROVIDER_IP]:4416"
```

replace `[YOUR_BGUTIL_PROVIDER_IP]` with the IP address of the server running the POT provider. The server must be 
reachable from the YTPTube container.

See the [bgutil-ytdlp-pot-provider](https://github.com/Brainicism/bgutil-ytdlp-pot-provider) project.

# Troubleshooting and submitting issues

Before asking a question or submitting an issue for YTPTube, please remember that YTPTube is only a wrapper for 
[yt-dlp](https://github.com/yt-dlp/yt-dlp). Any issues you might be experiencing with authentication to video websites, 
postprocessing, permissions, other `yt-dlp options` configurations which seem not to work, or anything else that 
concerns the workings of the underlying yt-dlp library, need not be opened on the YTPTube project.

To debug these problems, first run the `yt-dlp` binary directly, bypassing the UI. Once the command works, import its
options into a new `preset`.

## Via HTTP

If you have enabled the web terminal with the `YTP_CONSOLE_ENABLED` environment variable, go to `Other > Terminal` and
run the `yt-dlp` command. You can also open the download form, click `advanced options`, and then click the 
yellow terminal icon, `Run directly in console`.

## Via CLI 

Assuming your YTPTube container is called `ytptube`, run the following on your docker host to get a shell inside the container:

```bash
docker exec -ti ytptube bash
cd /downloads
yt-dlp ....
```

Once there, you can use the yt-dlp command freely.

# Run behind reverse proxy.

A reverse proxy can provide additional authentication and/or HTTPS support for YTPTube.

## Caddy http server

The following example Caddyfile gets a reverse proxy going behind [caddy](https://caddyserver.com).

```caddyfile
# If you are using sub-domain.
# make sure to change "ytptube:8081" to the actual name of your YTPTube container/port.
ytp.example.org {
  reverse_proxy ytptube:8081
}

# If you are using sub-folder, for example: https://example.org/ytptube/
# Also make sure to set the `YTP_BASE_PATH` environment variable to `/ytptube/`
# make sure to change "ytptube:8081" to the actual name of your YTPTube container/port.
example.org {
  redir /ytptube /ytptube/
  route /ytptube/* {
    reverse_proxy ytptube:8081
  }
}
```

# How to autoload yt-dlp plugins?

To load yt-dlp plugins in YTPTube, create a folder named `yt-dlp` inside `/config`. The path will be `/config/yt-dlp`.
Follow the [yt-dlp plugins docs](https://github.com/yt-dlp/yt-dlp?tab=readme-ov-file#plugins) to install the plugins.

Once you have installed the plugins, restart the container and the plugins will be auto-loaded on demand.

# How to load random backgrounds from WatchState or any other source?

YTPTube can pull random background images from different sources, including `WatchState`, another project of mine. Set the
`YTP_PICTURES_BACKENDS` environment variable to the following URL:

```env
YTP_PICTURES_BACKENDS=https://watchstate.ip/v1/api/system/images/background?apikey=[api_key]
```

Where `[api_key]` is the api key you get from your WatchState instance.

# How to use share folder or external storage as download target?

Mounting the share folder as the target for `/downloads` can cause permission or cross-device link errors. To avoid
these issues, mount the share folder as a named volume, then mount the named volume at `/downloads/smb` or
`/downloads/nfs`.

The root [`compose.yaml`](compose.yaml) contains examples of NFS and SMB mounts and volume definitions. Replace the 
server info before enabling them. Keep `/config` on local storage because SQLite does not support network filesystems.

> [!IMPORTANT]
> If you prefer, you can bypass YTPTube `download_path` and set it to `/` and completely manage your own mounts. However,
> please be aware that the file browser feature will expose whatever `download_path` is set to. **So, if you set it to `/`, 
> the file browser will expose the entire container filesystem including the `/config` directory.**

# The origin of the project.

The project first started as a fork [meTube](https://github.com/alexta69/metube), since then it has been completely 
rewritten and redesigned.
  
# How to use hardware acceleration for video transcoding?

As the container is rootless, we cannot do the necessary changes to the container to enable hardware acceleration.
However, We do have the drivers and ffmpeg already installed and the CPU transcoding should work regardless. To enable
hardware acceleration You need to alter your `compose.yaml` file to mount the necessary devices to the container. Here
is an example of how to do it for debian based systems.

The root [`compose.yaml`](compose.yaml) contains the optional device and group settings. Uncomment them and set
`VIDEO_GID` and `RENDER_GID` to the corresponding group IDs from the host.

This setup should enable VAAPI encoding in `x86_64` containers.

> [!NOTE]
> Your `video`, `render` group id might be different from mine, you can run the follow command in docker host server 
> to get the group ids for both groups.

```bash
cat /etc/group | grep -E 'render|video'

video:x:44:your_docker_username
render:x:105:your_docker_username
```

In my docker host the group id for `video` is `44` and for `render` is `105`. change what needed in the `compose.yaml`
file to match your setup.

YTPTube falls back to software encoding if hardware encoding fails. Set `YTP_STREAMER_VCODEC=libx264` to use
software encoding, or choose a supported hardware encoder such as `h264_vaapi` or `h264_nvenc` for your GPU.
Set `YTP_STREAMER_ACODEC` to choose the audio codec and `YTP_VAAPI_DEVICE` to select the VAAPI/QSV device.
See [utils.py](app/features/streaming/utils.py) for supported encoders.

# How to setup CI on Gitea?

The Docker container builder supports self-hosted repositories such as Gitea. Define two values in your repository
settings:

1. Create a secret named `GIT_TOKEN` and set it to your Gitea personal access token.
2. Create a variable named `REGISTRY` and set it to your docker registry, for example `gitea.domain.org`.

The `main.yml` workflow will then disable the Docker/GitHub container registries and use your Gitea repository instead.
The container name will be `REGISTRY/ytptube`, and the tags will match those used in the GitHub registry.

Unfortunately, the `native-builder.yml` workflow doesn't support self-hosted repositories at the moment.

# Getting No space left on device error

If you encounter this error: `OSError: [Errno 28] No space left on device` This indicates that either 
the `/tmp` or `/downloads` directory has run out of available space.

This issue commonly occurs when:

- `/tmp` is mounted as `tmpfs` (memory-based storage)
- Your system has limited RAM
- You're downloading large video files

Since videos are temporarily stored in `/tmp` before being moved to the final download location, memory-based storage 
may be insufficient for large downloads.

To fix the issue, modify your `compose.yaml` to use a disk-based directory for temporary files:

<details>
<summary>Temporary storage Compose example</summary>

```yaml
services:
  ytptube:
    user: "${UID:-1000}:${UID:-1000}"
    image: ghcr.io/arabcoders/ytptube:latest
    container_name: ytptube
    restart: unless-stopped
    ports:
      - "8081:8081"
    volumes:
      - ./config:/config:rw
      - ./downloads:/downloads/local:rw
      - ./temp:/tmp:rw
```

</details>

> [!NOTE]
> Replace the `tmpfs` mount with a local directory volume (`./temp:/tmp:rw`). This allows temporary files to use disk space instead of RAM.

Restart the container to apply the mount change. Temporary files will then use the mounted disk path instead of RAM.

# How to prevent loading screen during YouTube premieres?

During YouTube premieres, streams usually contain a loading screen of 1-5 minutes before the actual video content starts
playing. By default we wait for 5min + the duration of the video before starting the download to ensure we get the full video without
the loading screen. However, you can override the behavior by setting the following environment variable:

```env
YTP_LIVE_PREMIERE_BUFFER=10
```

Where `YTP_LIVE_PREMIERE_BUFFER` is the buffer time in minutes to add to the video duration before the download starts. 
This will help in case the premiere has a longer loading screen than usual.

# How to bypass some WAF challenges?

You need to setup [FlareSolverr](https://github.com/FlareSolverr/FlareSolverr) or a compatible alternative such 
as [Trawl](https://github.com/germondai/trawl) (which handles newer challenge formats) and then set 
the `YTP_FLARESOLVERR_URL` environment variable to point to your instance. For example:

The root [`compose.yaml`](compose.yaml) includes FlareSolverr and configures YTPTube to use it.

See the [FlareSolverr](https://github.com/FlareSolverr/FlareSolverr) and [Trawl](https://github.com/germondai/trawl)
projects.

# How to use the browser extractor?

Use this extractor when a site's media URL only appears after the page runs in a browser. Set `YTP_BROWSER_URL` to the
browser's remote debugging endpoint. The included [`compose.yaml`](compose.yaml) already sets it to:

```env
YTP_BROWSER_URL=http://127.0.0.1:9222
```

Select the `generic_browser` preset for downloads that need it. The preset forces yt-dlp's generic extractor, so do
not use it for sites supported by a dedicated extractor. The extractor waits up to 60 seconds for media. To use a
shorter limit, add this to the CLI options:

```bash
--extractor-args "generic:wait=30"
```

If the browser extractor fails, YTPTube falls back to the normal generic extractor.

The Compose example saves the browser profile in `./chrome-config`, so cookies and settings survive container recreation.

## How do I use cookies from the Chrome container?

Sign in to the site in the Chrome container. In [`compose.yaml`](compose.yaml), uncomment this read-only mount
under `services.ytptube.volumes`:

```yaml
- ./chrome-config/chromium:/chrome/chromium:ro
```

Recreate the YTPTube container with `docker compose up -d ytptube`. Add this to your preset's CLI options:

```bash
--cookies-from-browser chrome:/chrome/chromium
```

Allow about 30 seconds for Chrome to save cookie changes. Avoid mixing cookies from different accounts in the same preset.
For a Kubernetes example, see [Discussion #726](https://github.com/arabcoders/ytptube/discussions/726).

## When does a dedicated extractor use the browser integration?

When you set `YTP_BROWSER_URL`, dedicated extractors that support browser retries can use the configured browser
automatically. Keep your usual preset. If all responding player clients ask you to confirm that you are not a bot,
the extractor retries the video page in the browser.

If the page has no usable stream information, YTPTube keeps the original error. To disable the retry for a preset,
replace `EXTRACTOR` with the extractor name in the preset's CLI options:

```bash
--extractor-args "EXTRACTOR:browser=0"
```

---

# How do I change the UI language?

YTPTube supports multiple languages with RTL support. Currently the following languages are available:

**Available languages:**
- English (default)
- العربية (Arabic, RTL)
- Français (French)
- 中文 (Chinese)
- 日本語 (Japanese)

**Changing the language:**

1. Open the **Settings** panel (gear icon in the sidebar).
2. Select your preferred language from the **Language** dropdown.
3. The UI updates immediately and your choice is saved in a browser cookie (`ytptube_locale`).

**Automatic detection:**

On first visit, YTPTube attempts to detect your browser's preferred language and switches automatically if a matching 
translation is available.
