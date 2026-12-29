# HTTP API Documentation

This document describes the available endpoints and their usage. All endpoints return JSON responses (unless otherwise specified) and may require certain parameters (query, body, or path). Some endpoints serve static or streaming content (e.g., `.ts`, `.m3u8`, `.vtt` files).

> **Note**: Authenticated requests accept a session cookie, a Bearer API key, or the `apikey` query parameter. See [Authentication](#authentication).

- All responses use standard HTTP status codes to indicate success or error conditions.

---

## Table of Contents

- [HTTP API Documentation](#http-api-documentation)
  - [Table of Contents](#table-of-contents)
  - [Authentication](#authentication)
  - [Global Notes](#global-notes)
  - [Endpoints](#endpoints)
    - [GET /api/auth/status](#get-apiauthstatus)
    - [GET /api/auth/oidc/login](#get-apiauthoidclogin)
    - [GET /api/auth/oidc/callback](#get-apiauthoidccallback)
    - [POST /api/auth/setup](#post-apiauthsetup)
    - [POST /api/auth/login](#post-apiauthlogin)
    - [POST /api/auth/logout](#post-apiauthlogout)
    - [GET /api/auth/sessions](#get-apiauthsessions)
    - [DELETE /api/auth/sessions/{session\_id}](#delete-apiauthsessionssession_id)
    - [DELETE /api/auth/sessions](#delete-apiauthsessions)
    - [POST /api/auth/ws-ticket](#post-apiauthws-ticket)
    - [GET /api/auth/me](#get-apiauthme)
    - [PATCH /api/auth/account](#patch-apiauthaccount)
    - [GET /api/auth/api-keys](#get-apiauthapi-keys)
    - [POST /api/auth/api-keys](#post-apiauthapi-keys)
    - [DELETE /api/auth/api-keys/{id}](#delete-apiauthapi-keysid)
    - [GET /api/ping](#get-apiping)
    - [POST /api/yt-dlp/convert](#post-apiyt-dlpconvert)
    - [POST /api/yt-dlp/command/](#post-apiyt-dlpcommand)
    - [GET /api/yt-dlp/url/info](#get-apiyt-dlpurlinfo)
    - [GET /api/yt-dlp/shortcut/info](#get-apiyt-dlpshortcutinfo)
    - [GET /api/yt-dlp/shortcut/download/{token}](#get-apiyt-dlpshortcutdownloadtoken)
    - [GET /api/history/add](#get-apihistoryadd)
    - [POST /api/history](#post-apihistory)
    - [DELETE /api/history](#delete-apihistory)
    - [POST /api/history/{id}](#post-apihistoryid)
    - [GET /api/history/{id}](#get-apihistoryid)
    - [GET /api/history/{id}/thumbnail](#get-apihistoryidthumbnail)
    - [POST /api/history/{id}/rename](#post-apihistoryidrename)
    - [GET /api/history](#get-apihistory)
    - [GET /api/history/live](#get-apihistorylive)
    - [POST /api/history/start](#post-apihistorystart)
    - [POST /api/history/pause](#post-apihistorypause)
    - [POST /api/history/force-start](#post-apihistoryforce-start)
    - [POST /api/history/position](#post-apihistoryposition)
    - [POST /api/history/cancel](#post-apihistorycancel)
    - [POST /api/history/{id}/requeue](#post-apihistoryidrequeue)
    - [POST /api/history/retry](#post-apihistoryretry)
    - [DELETE /api/history/{id}/archive](#delete-apihistoryidarchive)
    - [POST /api/history/{id}/archive](#post-apihistoryidarchive)
    - [POST /api/history/{id}/nfo](#post-apihistoryidnfo)
    - [GET /api/archiver](#get-apiarchiver)
    - [POST /api/archiver](#post-apiarchiver)
    - [DELETE /api/archiver](#delete-apiarchiver)
    - [GET /api/tasks](#get-apitasks)
    - [POST /api/tasks](#post-apitasks)
    - [GET /api/tasks/{id}](#get-apitasksid)
    - [DELETE /api/tasks/{id}](#delete-apitasksid)
    - [PATCH /api/tasks/{id}](#patch-apitasksid)
    - [PUT /api/tasks/{id}](#put-apitasksid)
    - [POST /api/tasks/inspect](#post-apitasksinspect)
    - [POST /api/tasks/{id}/mark](#post-apitasksidmark)
    - [DELETE /api/tasks/{id}/mark](#delete-apitasksidmark)
    - [POST /api/tasks/{id}/metadata](#post-apitasksidmetadata)
    - [GET /api/tasks/definitions/](#get-apitasksdefinitions)
    - [POST /api/tasks/definitions/inspect](#post-apitasksdefinitionsinspect)
    - [GET /api/tasks/definitions/impersonate-targets](#get-apitasksdefinitionsimpersonate-targets)
    - [GET /api/tasks/definitions/{id}](#get-apitasksdefinitionsid)
    - [POST /api/tasks/definitions/](#post-apitasksdefinitions)
    - [PUT /api/tasks/definitions/{id}](#put-apitasksdefinitionsid)
    - [PATCH /api/tasks/definitions/{id}](#patch-apitasksdefinitionsid)
    - [DELETE /api/tasks/definitions/{id}](#delete-apitasksdefinitionsid)
    - [GET /api/playback/{media\_id}](#get-apiplaybackmedia_id)
    - [PUT /api/playback/{media\_id}](#put-apiplaybackmedia_id)
    - [POST /api/player/open/{file}](#post-apiplayeropenfile)
    - [PUT /api/player/leases/{id}](#put-apiplayerleasesid)
    - [DELETE /api/player/leases/{id}](#delete-apiplayerleasesid)
    - [GET/HEAD /api/player/media/{resource}/file](#gethead-apiplayermediaresourcefile)
    - [GET /api/player/media/{resource}/stream.m3u8](#get-apiplayermediaresourcestreamm3u8)
    - [GET /api/player/media/{resource}/segments/{index}.ts](#get-apiplayermediaresourcesegmentsindexts)
    - [GET /api/player/media/{resource}/subtitles/{track}](#get-apiplayermediaresourcesubtitlestrack)
    - [GET /api/player/media/{resource}/fonts/{font}](#get-apiplayermediaresourcefontsfont)
    - [GET /api/file/ffprobe/{file:.\*}](#get-apifileffprobefile)
    - [GET /api/file/info/{file:.\*}](#get-apifileinfofile)
    - [GET /api/file/browser/{path:.\*}](#get-apifilebrowserpath)
    - [POST /api/file/actions](#post-apifileactions)
    - [POST /api/file/download](#post-apifiledownload)
    - [GET /api/file/download/{token}](#get-apifiledownloadtoken)
    - [GET /api/download/{filename}](#get-apidownloadfilename)
    - [GET /api/toolbox/tools](#get-apitoolboxtools)
    - [GET /api/toolbox/definitions](#get-apitoolboxdefinitions)
    - [GET /api/toolbox/definitions/{id}](#get-apitoolboxdefinitionsid)
    - [POST /api/toolbox/definitions](#post-apitoolboxdefinitions)
    - [PUT /api/toolbox/definitions/{id}](#put-apitoolboxdefinitionsid)
    - [DELETE /api/toolbox/definitions/{id}](#delete-apitoolboxdefinitionsid)
    - [POST /api/toolbox/jobs](#post-apitoolboxjobs)
    - [GET /api/toolbox/jobs](#get-apitoolboxjobs)
    - [GET /api/toolbox/jobs/{id}](#get-apitoolboxjobsid)
    - [POST /api/toolbox/jobs/{id}/cancel](#post-apitoolboxjobsidcancel)
    - [DELETE /api/toolbox/jobs/{id}](#delete-apitoolboxjobsid)
    - [GET /api/random/background](#get-apirandombackground)
    - [GET /api/presets](#get-apipresets)
    - [GET /api/presets/{id}](#get-apipresetsid)
    - [POST /api/presets](#post-apipresets)
    - [PATCH /api/presets/{id}](#patch-apipresetsid)
    - [PUT /api/presets/{id}](#put-apipresetsid)
    - [DELETE /api/presets/{id}](#delete-apipresetsid)
    - [GET /api/dl\_fields/](#get-apidl_fields)
    - [POST /api/dl\_fields/](#post-apidl_fields)
    - [GET /api/dl\_fields/{id}](#get-apidl_fieldsid)
    - [PATCH /api/dl\_fields/{id}](#patch-apidl_fieldsid)
    - [PUT /api/dl\_fields/{id}](#put-apidl_fieldsid)
    - [DELETE /api/dl\_fields/{id}](#delete-apidl_fieldsid)
    - [GET /api/settings/](#get-apisettings)
    - [GET /api/settings/{group}](#get-apisettingsgroup)
    - [PATCH /api/settings/{group}](#patch-apisettingsgroup)
    - [GET /api/retries/](#get-apiretries)
    - [POST /api/retries/](#post-apiretries)
    - [POST /api/retries/test](#post-apiretriestest)
    - [GET /api/retries/{id}](#get-apiretriesid)
    - [PATCH /api/retries/{id}](#patch-apiretriesid)
    - [PUT /api/retries/{id}](#put-apiretriesid)
    - [DELETE /api/retries/{id}](#delete-apiretriesid)
    - [GET /api/conditions/](#get-apiconditions)
    - [POST /api/conditions/](#post-apiconditions)
    - [POST /api/conditions/test](#post-apiconditionstest)
    - [GET /api/conditions/{id}](#get-apiconditionsid)
    - [PATCH /api/conditions/{id}](#patch-apiconditionsid)
    - [PUT /api/conditions/{id}](#put-apiconditionsid)
    - [DELETE /api/conditions/{id}](#delete-apiconditionsid)
    - [GET /api/logs](#get-apilogs)
    - [GET /api/logs/stream](#get-apilogsstream)
    - [GET /api/logs/level](#get-apilogslevel)
    - [POST /api/logs/level/{level}](#post-apilogslevellevel)
    - [GET /api/notifications/](#get-apinotifications)
    - [GET /api/notifications/events/](#get-apinotificationsevents)
    - [POST /api/notifications/](#post-apinotifications)
    - [GET /api/notifications/{id}](#get-apinotificationsid)
    - [PATCH /api/notifications/{id}](#patch-apinotificationsid)
    - [PUT /api/notifications/{id}](#put-apinotificationsid)
    - [DELETE /api/notifications/{id}](#delete-apinotificationsid)
    - [POST /api/yt-dlp/archive\_id/](#post-apiyt-dlparchive_id)
    - [POST /api/notifications/test](#post-apinotificationstest)
    - [GET /api/yt-dlp/options](#get-apiyt-dlpoptions)
    - [GET /api/system/configuration](#get-apisystemconfiguration)
    - [GET /api/system/folders](#get-apisystemfolders)
    - [GET /api/system/diagnostics](#get-apisystemdiagnostics)
    - [GET /api/system/limits](#get-apisystemlimits)
    - [GET /api/stats/latest](#get-apistatslatest)
    - [GET /api/stats/history](#get-apistatshistory)
    - [GET /api/stats/bottlenecks](#get-apistatsbottlenecks)
    - [GET /api/stats/stream](#get-apistatsstream)
    - [POST /api/system/terminal](#post-apisystemterminal)
    - [GET /api/system/terminal](#get-apisystemterminal)
    - [GET /api/system/terminal/active](#get-apisystemterminalactive)
    - [GET /api/system/terminal/{session\_id}](#get-apisystemterminalsession_id)
    - [DELETE /api/system/terminal/{session\_id}](#delete-apisystemterminalsession_id)
    - [GET /api/system/terminal/{session\_id}/stream](#get-apisystemterminalsession_idstream)
    - [POST /api/system/pause](#post-apisystempause)
    - [POST /api/system/resume](#post-apisystemresume)
    - [POST /api/system/shutdown](#post-apisystemshutdown)
    - [POST /api/system/check-updates](#post-apisystemcheck-updates)
    - [GET /api/dev/loop](#get-apidevloop)
    - [GET /api/dev/pip](#get-apidevpip)
    - [GET /api/docs/{file}](#get-apidocsfile)
  - [WebSocket API](#websocket-api)
    - [Connection](#connection)
    - [Authentication](#authentication-1)
    - [Message Format](#message-format)
    - [Client Events (Client -> Server)](#client-events-client---server)
      - [`add_url`](#add_url)
      - [`item_cancel`](#item_cancel)
      - [`item_delete`](#item_delete)
      - [`item_start`](#item_start)
      - [`item_pause`](#item_pause)
    - [Server Events (Server -> Client)](#server-events-server---client)
      - [Connection Events](#connection-events)
        - [`config_update`](#config_update)
        - [`connected`](#connected)
      - [Logging Events](#logging-events)
        - [`log_info`](#log_info)
        - [`log_success`](#log_success)
        - [`log_warning`](#log_warning)
        - [`log_error`](#log_error)
      - [Download Queue Events](#download-queue-events)
        - [`item_added`](#item_added)
        - [`item_updated`](#item_updated)
        - [`item_cancelled`](#item_cancelled)
        - [`item_deleted`](#item_deleted)
        - [`item_bulk_deleted`](#item_bulk_deleted)
        - [`item_moved`](#item_moved)
        - [`item_status`](#item_status)
        - [`paused`](#paused)
        - [`resumed`](#resumed)
      - [Toolbox Events](#toolbox-events)
        - [`toolbox_job`](#toolbox_job)
  - [Error Responses](#error-responses)

---

## Authentication

Server installations create the first account at `/setup`. Complete setup before exposing a new installation to an
untrusted network. The first person who completes setup becomes the administrator.

API requests accept these credentials:

1. Session cookie:

   A successful login or setup creates a session cookie. Send that cookie with subsequent requests.

2. Bearer API key:

   ```text
   Authorization: Bearer ytp_<key>
   ```

3. Query parameter with an API key:

   ```text
   ?apikey=ytp_<key>
   ```

Use an authorization header when possible. URLs can appear in browser history and proxy logs.

`YTP_DISABLE_AUTH=true` disables the auth endpoints except `GET /api/auth/status`. Disabled auth endpoints 
return `FEATURE_DISABLED`. `YTP_CORS_ORIGINS` accepts a comma-separated origin allowlist; `*` allows requests 
without cookie credentials from any origin.

External authentication is configured in `{YTP_CONFIG_PATH}/config.toml`, normally `/config/config.toml`, See the
[Authentication guide](docs/authentication.md) for the OIDC and trusted reverse-proxy configuration and its security
requirements. `YTP_TRUSTED_PROXIES` only controls client IP metadata resolution from `X-Forwarded-For`; it is separate
from `auth.remote_user.trusted_proxies`.

---

## Global Notes

- **Content-Type**  
  - Requests expecting a JSON body should include `Content-Type: application/json`.  
  - Responses typically include `Content-Type: application/json`, unless returning a file or streaming resource.

- **Status Codes**  
  - `200 OK` on success.  
  - `4xx` on client errors (e.g., missing parameters).  
  - `5xx` on server errors (e.g., unexpected failures).

- **Error Responses**
  All error responses return a JSON object with the following fields:
  ```json
  {
    "error": "Human-readable error message in English (fallback for non-i18n clients).",
    "code": "STABLE_ERROR_CODE",
    "params": {
      "resource": "api.resources.preset",
      "field": "api.fields.url"
    },
    "detail": "Additional dynamic context (string or validation error array).",
    "message": "Optional secondary message (e.g. raw exception text)."
  }
  ```

  **Field reference:**

  | Field     | Type          | Always present | Description                                                    |
  | --------- | ------------- | -------------- | -------------------------------------------------------------- |
  | `error`   | string        | Yes            | English error message                                          |
  | `code`    | string        | Yes            | Stable, machine-readable error code. See table below.          |
  | `params`  | object        | No             | Interpolation parameters for localized templates.              |
  | `detail`  | string\|array | No             | Dynamic error detail. For validation errors.                   |
  | `message` | string        | No             | Secondary message (e.g. raw exception text from a dependency). |

  **Stable error codes:**

  | Code                | HTTP Status | Template                                             | Params                |
  | ------------------- | ----------- | ---------------------------------------------------- | --------------------- |
  | `BAD_REQUEST`       | 400         | `The request is invalid.`                            | none                  |
  | `REQUIRED`          | 400         | `{field} is required.`                               | `field`               |
  | `INVALID`           | 400         | `Invalid {field}.`                                   | `field`               |
  | `VALIDATION_FAILED` | 400         | `Validation failed.`                                 | none (`detail` array) |
  | `ALREADY_EXISTS`    | 409         | `{resource} already exists.`                         | `resource`            |
  | `UNAUTHORIZED`      | 401         | `Authentication is required.`                        | none                  |
  | `FORBIDDEN`         | 403         | `You do not have permission to perform this action.` | none                  |
  | `FEATURE_DISABLED`  | 403         | `{feature} is disabled.`                             | `feature`             |
  | `NOT_FOUND`         | 404         | `{resource} was not found.`                          | `resource`            |
  | `TOO_MANY_REQUESTS` | 429         | `Too many requests.`                                 | none                  |
  | `OPERATION_FAILED`  | 400/500     | `Operation failed.`                                  | none                  |
  | `TIMEOUT`           | 504         | `The operation timed out.`                           | none                  |
  | `INTERNAL_ERROR`    | 500         | `Internal server error.`                             | none                  |

  **`params` value conventions:**

  - `api.resources.*` - e.g. `api.resources.preset`, `api.resources.task`, `api.resources.file`, `api.resources.item`
  - `api.fields.*` - e.g. `api.fields.url`, `api.fields.name`, `api.fields.ids`, `api.fields.args`
  - `api.features.*` - e.g. `api.features.console`, `api.features.monitoring`, `api.features.fileLogging`

  Clients that implement i18n should resolve `api.*` param values to localized strings before interpolating them into 
  the error code template. The English `error` field should only be used as a fallback.

---

## Endpoints

### GET /api/auth/status
**Purpose**: Return authentication state.

**Response**:
```json
{
  "disabled": false,
  "setup_required": true,
  "authenticated": false,
  "user": null,
  "oidc_available": false,
  "auth_method": null
}
```

**Notes**:
- This endpoint is public.
- When authenticated, `user` is `{ "id": 1, "username": "name" }`.
- `oidc_available` indicates whether OIDC login is configured and available.
- `auth_method` is `"remote_user"`, `"session"`, or `null`.

---

### GET /api/auth/oidc/login
**Purpose**: Start OIDC login.

The endpoint redirects the browser to the configured OIDC provider.

---

### GET /api/auth/oidc/callback
**Purpose**: Complete OIDC login after the provider redirects the browser back to YTPTube.

On success, YTPTube creates a normal local session for the configured `external_user` account. The endpoint returns an
error response when the callback cannot be completed.

---

### POST /api/auth/setup
**Purpose**: Create the first user and start a session.

**Body**:
```json
{
  "username": "name",
  "password": "password"
}
```

**Response** (`201`):
```json
{
  "user": {
    "id": 1,
    "username": "name"
  }
}
```

**Error Responses**:
- `ALREADY_EXISTS` (`409`): Returned once any user exists.

---

### POST /api/auth/login
**Purpose**: Authenticate a user and start a session.

**Body**:
```json
{
  "username": "name",
  "password": "password"
}
```

**Response** (`200`):
```json
{
  "user": {
    "id": 1,
    "username": "name"
  }
}
```

**Error Responses**:
- `TOO_MANY_REQUESTS` (`429`): Returned with `Retry-After: XX` after repeated attempts from the same client.

---

### POST /api/auth/logout
**Purpose**: Revoke the current cookie session.

**Response** (`204`): Empty response body.

**Notes**:
- Revoking the current cookie session clears its cookie.

---

### GET /api/auth/sessions
**Purpose**: List the authenticated user’s active browser sessions, newest first.

**Response**:
```json
{
  "items": [
    {
      "id": 1,
      "created_at": "2026-01-01 00:00:00",
      "expires_at": "2026-01-31 00:00:00",
      "user_agent": "Mozilla/5.0 ...",
      "ip": "192.0.2.10",
      "current": true
    }
  ]
}
```

**Notes**:
- Existing sessions are invalidated when the session metadata migration is applied.

---

### DELETE /api/auth/sessions/{session_id}
**Purpose**: Revoke one of the authenticated user’s sessions.

**Path Parameter**:
- `session_id`: Session ID to revoke.

**Response** (`204`): Empty response body.

**Error Responses**:
- `NOT_FOUND` (`404`): Returned for malformed, missing, or non-owned IDs.

**Notes**:
- Deleting the current cookie session also clears the cookie.

---

### DELETE /api/auth/sessions
**Purpose**: Revoke all other authenticated user sessions while preserving the current cookie session.

**Response** (`204`): Empty response body.

**Error Responses**:
- `BAD_REQUEST` (`400`): Returned when no valid session cookie is provided.

**Notes**:
- Works with cookies only.

---

### POST /api/auth/ws-ticket
**Purpose**: Create a WebSocket handshake ticket for split-origin frontends.

**Response** (`201`):
```json
{
  "ticket": "ytp_ws_random-value",
  "expires_in": 30
}
```

**Notes**:
- The ticket is consumed from `GET /ws?ticket=...` and must not be reused.
- It is not accepted by normal HTTP API routes.

---

### GET /api/auth/me
**Purpose**: Return the authenticated user.

**Response**:
```json
{
  "user": {
    "id": 1,
    "username": "name"
  }
}
```

---

### PATCH /api/auth/account
**Purpose**: Change the authenticated account username and/or password.

**Body**:
```json
{
  "current_password": "password",
  "username": "new-name",
  "password": "new-password"
}
```

**Response**:
```json
{
  "user": {
    "id": 1,
    "username": "new-name"
  }
}
```

**Error Responses**:
- `REQUIRED` (`400`): Returned when neither `username` nor `password` is provided.

**Notes**:
- At least one of `username` or `password` is required.
- Password changes revoke old sessions and issue a fresh cookie session.

---

### GET /api/auth/api-keys
**Purpose**: List the authenticated user’s API keys.

**Response**:
```json
{
  "items": [
    {
      "id": 1,
      "name": "browser",
      "hint": "AbCd1234",
      "created_at": "2026-01-01 00:00:00",
      "last_used_at": null
    }
  ]
}
```

---

### POST /api/auth/api-keys
**Purpose**: Create a named API key.

**Body**:
```json
{
  "name": "browser"
}
```

**Response** (`201`):
```json
{
  "id": 1,
  "name": "browser",
  "hint": "AbCd1234",
  "created_at": "2026-01-01 00:00:00",
  "last_used_at": null,
  "key": "ytp_random-value"
}
```

**Notes**:
- The plaintext key is returned only once.

---

### DELETE /api/auth/api-keys/{id}
**Purpose**: Revoke an API key owned by the authenticated user.

**Path Parameter**:
- `id`: API key ID to revoke.

**Response** (`204`): Empty response body.

**Error Responses**:
- `NOT_FOUND` (`404`): Returned for missing or cross-user IDs.

---

### GET /api/ping
**Purpose**: Health-check endpoint.  
**Response**:
```json
{
  "status": "pong"
}
```

**Notes**:
- IDs are integer values generated by the database.

---

### POST /api/yt-dlp/convert
**Purpose**: Convert a string of yt-dlp options into a JSON-friendly structure.

**Body**:
```json
{
  "args": "<string>"
}
```
**Example**:
```json
{
  "args": "--write-sub --embed-subs"
}
```
**Response**:  
```json
{
    "opts": { ... },
    "output_template": "...",
    "download_path": "...",
    "removed_options": ["option1", "option2"]  // optional, only if options were removed
}
```
or an error (see [Error Responses](#error-responses) for the full format):
```json
{
  "error": "Failed to parse command options for yt-dlp. '<reason>'.",
  "code": "INVALID",
  "params": { "field": "api.fields.args" },
  "detail": "<reason>"
}
```

---

### POST /api/yt-dlp/command/
**Purpose**: Build a complete yt-dlp CLI command string with priority-based argument merging from user input, presets, and defaults.

**Body**: JSON object:
```json
{
  "url": "https://example.com/video",// required - item url
  "preset": "preset_name",           // optional - preset name to apply
  "folder": "subfolder",             // optional - output folder (relative to download_path)
  "template": "%(title)s.%(ext)s",   // optional - output filename template
  "cli": "--write-sub --embed-subs", // optional - additional yt-dlp CLI arguments
  "cookies": "cookie_string"         // optional - authentication cookies as string
}
```

If cookies are given, they will be stored in a temporary file and the appropriate `--cookies <file>` argument 
will be added to the command.

**Priority System** (User > Preset > Default):
1. **User fields** take highest priority (from request body)
2. **Preset fields** used only if user didn't provide them
3. **Default fields** used as final fallback (from configuration)

**Response**:
```json
{
  "command": "--output-path /downloads/subfolder --output %(title)s.%(ext)s --write-sub --embed-subs https://example.com/video"
}
```

**Error Responses**:
- `400 Bad Request` if body is invalid JSON or Item format validation fails
- `400 Bad Request` if CLI command building fails

---

### GET /api/yt-dlp/url/info
**Purpose**: Retrieves metadata (info) for a provided URL without adding it to the download queue.

**Query Parameters**:
- `url=<video-url>` (required) - URL, or a yt-dlp search target such as `ytsearch:query` or `ytsearch10:query`.
- `preset=<preset-name>` (optional) - The preset to use for extracting info.
- `force=true` (optional) - Force fetch new info instead of using cache.
- `args=<yt-dlp-command-opts>` (optional) - The yt-dlp command options to apply to the info extraction.
- `entries=true` (optional) - Preserve playlist entries in the response for playlist selection.
- Conditions using only URL-derived fields apply their CLI options before extraction.

**Response** (example):
```json
{
  "title": "...",
  "duration": 123.4,
  "extractor": "youtube",
  "is_archived": false,
  "entries": [
    {
      "url": "https://youtube.com/watch?v=...",
      "archive_id": "youtube ...",
      "is_archived": false,
      "playlist": "...",
      "playlist_index": 1,
      "playlist_count": 10
    }
  ],
  "_cached": {
    "status": "miss|hit",
    "preset": "<preset-name>",
    "cli_args": "<yt-dlp-command-opts>",
    "key": "<hash>",
    "ttl": 300,
    "ttl_left": 299.82,
    "expires": 1690430096.429
  },
  ...
}
```
or an error:
```json
{
  "error": "text"
}
```
- If the URL is invalid or missing, returns `400 Bad Request`.
- Search previews accept a bare prefix (one result) or a positive numeric suffix from 1 through 100. Empty queries,
  unknown prefixes, counts above 100, and the `all` suffix are rejected with `400 Bad Request`.
- If the preset is specified and not found, returns `404 Not Found`.

---

### GET /api/yt-dlp/shortcut/info
**Purpose**: Extracts fresh metadata and prepares one automatic `best` single-file download.

**Query Parameters**:
- `url=<source-url>` (required): URL to extract.
- `preset=<preset-name>` (optional): Preset used for cookies, and proxy configuration.

**Response**:
```json
{
  "id": "abc123",
  "title": "Example",
  "format": "18 - 640x360 (360p)",
  "format_id": "18",
  "ext": "mp4",
  "format_note": "360p",
  "width": 640,
  "height": 360,
  "resolution": "640x360",
  "duration": 123,
  "media_type": "video+audio",
  "vcodec": "avc1.42001E",
  "acodec": "mp4a.40.2",
  "filename": "Example.mp4",
  "filesize": 48234567,
  "download_url": "/api/yt-dlp/shortcut/download/token"
}
```

**Error Responses**:
- `400 Bad Request` if the URL is missing or invalid, the source is a playlist or live item, or yt-dlp does not select a directly downloadable HTTP(S) format.
- `404 Not Found` if the preset does not exist.
- `500 Internal Server Error` if metadata extraction fails unexpectedly.

**Notes**:
- The endpoint always uses yt-dlp's `best` single-file selection. Users do not select a format.
- Preset format and output rules are ignored. Presets contribute only access, network, and extraction settings.
- HLS/DASH manifests and fragmented formats are not supported.
- The response omits unavailable metadata fields.
- The download token expires after 6 hours and is not persisted.

---

### GET /api/yt-dlp/shortcut/download/{token}
**Purpose**: Stream the format prepared by `GET /api/yt-dlp/shortcut/info` through YTPTube.

**Path Parameter**:
- `token`: Token returned in the shortcut info response's `download_url`.

**Request Headers**:
- `Range` (optional): One byte range in the form `bytes=start-end`, `bytes=start-`, or `bytes=-suffix`.

**Response**:
- `200 OK` with the complete media stream.
- `206 Partial Content` with the requested byte range.
- The response includes `Content-Type`, `Content-Disposition: attachment`, `Cache-Control: no-store`, and available upstream range and length headers.

**Error Responses**:
- `400 Bad Request` if the token is invalid or expired, its cached target is invalid, or the `Range` header is malformed, multiple, reversed, or has a zero-length suffix.
- `502 Bad Gateway` if the upstream media request fails or returns an unsupported status.

**Notes**:
- Responses are streamed without buffering the complete media file.
- Preset and extractor headers, applicable cookies, and proxy settings are used for the upstream request.

---

### GET /api/history/add
**Purpose**: Add a single URL to the download queue with a GET request.

**Query Parameters**:
- `url=<video-url>`
- `preset=<preset-name>`

**Response**:
```json
{
  "status": true|false, # true if added to the queue. false otherwise.
  "message": "..." # the response message.
}
```

- If `url` is missing, returns `400 Bad Request`.
- If `preset` is set and not found, returns `404 Not Found`.

> [!NOTE]
> This convenience endpoint adds one queue item without a full JSON body and does not support every option accepted by
> `POST /api/history`. It returns a simple JSON object with `status` and `message` fields, which is useful for bookmarklets
> and simple scripts.

---

### POST /api/history
**Purpose**: Add one or multiple items (URLs) to the download queue via JSON body.  

**Body**:
```json5
// Single item
{
  "url": "https://youtube.com/watch?v=...", // -- required. The video URL to download.
  "preset": "default", // -- optional. The preset to use for this item.
  "folder": "my_channel/foo", // -- optional. The folder to save the item in, relative to the `download_path`.
  "cookies": "...", // -- optional. If provided, it MUST BE in Netscape HTTP Cookie format.
  "template": "%(title)s.%(ext)s", // -- optional. The filename template to use for this item.
  "cli": "--write-subs --embed-subs", // -- optional. Additional command options for yt-dlp to apply to this item.
  "auto_start": true, // -- optional. Whether to auto-start the download after adding it. Defaults to true.
  "extras": {
    "ignore_conditions": ["123", "My Condition"] // -- optional. Skip matching conditions by id string or exact name for this request only. Use ["*"] to ignore all conditions.
  }
}

// Or multiple items (array of objects)
[
  {
    "url": "...",
    "preset": "default",
    ...
  },
  {
    "url": "...",
    ...
  }
]

// Or multiple URLs with shared options
{
  "preset": "default",
  "folder": "my_channel/foo",
  "cookies": "...",
  "urls": [
    "https://youtube.com/watch?v=...",
    { "url": "https://youtube.com/watch?v=...", "folder": "my_channel/bar", "cookies": "" }
  ]
}
```
**Response**:
```json
[
  {
    "status": "queued",
  },
  ...
]
```
- If any item is invalid (e.g., missing `url`), returns `400 Bad Request`.
- `413 Content Too Large` (`REQUEST_TOO_LARGE`).

---

### DELETE /api/history
**Purpose**: Delete items from either the "queue" or the "done" history.

**Body Parameters**:
- `type` (string, required): Type of items - `"queue"` or `"done"`
- `ids` (array, optional): List of specific item IDs to delete. If provided, `status` filter is ignored
- `status` (string, optional): Filter by status (e.g., `"finished"`, `"!finished"`, `"finished,skip"`, `"!finished,!skip"`). Required if `ids` not provided
- `remove_file` (boolean, optional): Whether to delete files from disk. Default: `true`.

> [!NOTE]
> `remove_file` is only considered if `YTP_REMOVE_FILES=true` is set. otherwise, files will not be deleted from disk even if `remove_file` is `true`.

**Request Examples**:

**Delete specific items by IDs:**
```json
{
  "type": "done",
  "ids": ["<id1>", "<id2>"],
  "remove_file": true
}
```

**Delete all finished items (filter mode):**
```json
{
  "type": "done",
  "status": "finished",
  "remove_file": true
}
```

**Delete all non-finished items (exclusion filter):**
```json
{
  "type": "done",
  "status": "!finished",
  "remove_file": false
}
```

**Delete all completed and skipped items in one request:**
```json
{
  "type": "done",
  "status": "finished,skip",
  "remove_file": false
}
```

**Response**:
```json
{
  "<id1>": "status",
  "<id2>": "status",
  ...
}
```

**Response (Filter mode with deleted count)**:
```json
{
  "items":{
    "<id1>": "status",
    "<id2>": "status",
    ...
  },
  "deleted": 5
}
```

**Error Responses**:
- `400 Bad Request` if parameters are invalid:
  ```json
  { "error": "type is required." }
  { "error": "either 'ids' or 'status' filter is required." }
  { "error": "type must be 'queue' or 'done'." }
  ```

**Notes**:
- When using filter mode, all matching items will be deleted.
- Filter mode with `{ "status": "!finished" }` is useful for cleaning up failed/pending downloads.
- `status` also accepts comma-separated include filters (`finished,skip`) and comma-separated exclude filters (`!finished,!skip`).
- Filter mode returns a `deleted` count indicating how many items were removed.

---

### POST /api/history/{id}
**Purpose**: Update an item in the `completed` history.

**Path Parameter**:
- `id` = Unique item ID.

**Body** (example):
```json
{
  "title": "My Custom Title",
  "someOtherField": "new-value"
}
```
**Response**:
```json
{
  "title": "My Custom Title",
  ....
}
```
or an error:
```json
{
  "error": "text"
}
```

- `200 OK` with updated item if successful.
- `304 Not Modified` if nothing changed.
- `404 Not Found` if the item doesn’t exist.
- `400 Bad Request` if id is missing or the body is empty.

---

### GET /api/history/{id}
**Purpose**: View details of a specific item in the database.

**Path Parameter**:
- `id` = Unique item ID.

**Response**:
```json
{
  "_id": "<uuid>",
  "title": "Video Title",
  "url": "https://youtube.com/watch?v=...",
  ....
}
```
or an error:
```json
{
  "error": "text"
}
```

- `200 OK` If the item exists and is returned.
- `404 Not Found` if the item doesn’t exist.
- `400 Bad Request` if id is missing.

---

### GET /api/history/{id}/thumbnail
**Purpose**: Return thumbnail for a downloaded item.

**Path Parameter**:
- `id` = item ID.

**Behavior**:
- Returns an existing local sidecar or artwork image when available.
- Otherwise generates a representative frame thumbnail with `ffmpeg` and caches it if enabled.

**Response**:
- `200 OK` with an image file response.
- `404 Not Found` if the item, downloaded file, or local thumbnail is not available.
- `400 Bad Request` if `id` is missing.

**Notes**:
- Audio-only files return `404` unless a local image sidecar already exists.

---

### POST /api/history/{id}/rename
**Purpose**: Rename a downloaded history file and its sidecars.

**Path Parameter**:
- `id` = Unique history item ID.

**Body**:
```json
{
  "new_name": "renamed_video.mp4"
}
```

**Response**:
```json
{
  "_id": "<uuid>",
  "title": "Video Title",
  "url": "https://youtube.com/watch?v=...",
  ....
}
```

**Error Responses**:
- `400 Bad Request` if `id` or `new_name` is missing, `new_name` is not a filename, or the item has no downloaded file.
- `404 Not Found` if the item does not exist.
- `409 Conflict` if the rename destination already exists.
- `500 Internal Server Error` if the filesystem rename fails unexpectedly.

**Notes**:
- Uses the same file rename behavior as the file browser actions.
- Renames matching sidecar files together with the main media file.

---

### GET /api/history
**Purpose**: Returns the download queue and/or download history with optional pagination support.

**Query Parameters**:
- `type` (optional): Type of items to return. Default: `all`
  - `all` (default): Returns both queue and history (legacy behavior, no pagination)
  - `queue`: Returns only queue items (with pagination)
  - `done`: Returns only history items (with pagination)
- `page` (optional): Page number (1-indexed). Default: `1`. Only used when `type != all`
- `per_page` (optional): Items per page. Default: `config.default_pagination`, Max: `200`. Only used when `type != all`
- `order` (optional): Sort order. Default: `DESC`. Only used when `type != all`
  - `DESC`: Newest items first (descending by creation date)
  - `ASC`: Oldest items first (ascending by creation date)
- `status` (optional): Filter items by status. Only used when `type != all`
  - Use status value to include only items with that status (e.g., `status=finished`)
  - Prefix with `!` to exclude items with that status (e.g., `status=!finished`)
  - Common status values: `finished`, `downloading`, `pending`, `error`
- `source_id` (optional): Positive task source ID. Filters records by numeric `extras.source_id`.

**Response (when `type=all` or no type set)** - Legacy format:
```json
{
  "queue": [
    { 
      "id": "abc123",
      "url": "https://example.com/video",
      "title": "Video Title",
      "status": "downloading",
      ...
    },
    ...
  ],
  "history": [
    {
      "id": "def456", 
      "url": "https://example.com/video2",
      "title": "Completed Video",
      "status": "finished",
      ...
    },
    ...
  ]
}
```

**Response (when `type=queue` or `type=done`)** - Paginated format:
```json
{
  "type": "done",
  "pagination": {
    "page": 1,
    "per_page": 50,
    "total": 1,
    "total_pages": 1,
    "has_next": false,
    "has_prev": false
  },
  "items": [
    {
      "id": "abc123",
      "url": "https://example.com/video",
      "title": "Video Title",
      "status": "error",
      "extractor": "example",
      "retry": {
        "rule": { "id": 5, "name": "Temporary server error" },
        "status": "waiting",
        "attempt": 2,
        "limit": 3,
        "delay": 300,
        "fresh": false,
        "retry_at": "2026-12-24T11:05:00+00:00"
      }
    }
  ]
}
```

**Error Responses**:
- `400 Bad Request` if parameters are invalid:
  ```json
  { "error": "type must be one of all, queue, done." }
  { "error": "page must be >= 1." }
  { "error": "per_page must be between 1 and 1000." }
  { "error": "order must be ASC or DESC." }
  { "error": "page and per_page must be valid integers." }
  ```

**Notes**:
- The `type=all` behavior is considered legacy and will be removed in future versions
- For large datasets, use paginated requests (`type=queue` or `type=done`) for better performance
- The `items` array contains ItemDTO objects serialized to JSON
- Failed non-live items in `type=done` include `extractor` and `retry` in list, detail and update responses.
- `retry.status`: `disabled`, `unmatched`, `exhausted`, `waiting` or `eligible`.
- `extractor`, `retry.rule` and `retry.retry_at` (UTC) can be `null`.

**Examples**:
```bash
# Get all finished items from history
GET /api/history?type=done&status=finished

# Get all items except finished ones
GET /api/history?type=done&status=!finished

# Get only downloading items from queue
GET /api/history?type=queue&status=downloading

# Get all items except errors, with pagination
GET /api/history?type=done&status=!error&page=2&per_page=50

# Combine with sorting - oldest pending items first
GET /api/history?type=queue&status=pending&order=ASC
```

---

### GET /api/history/live
**Purpose**: Get live queue data with real-time download progress.

This endpoint returns the current state of active downloads from memory.

**Query Parameters**:
- `limit` (optional): Override the configured queue display limit for this request. `0` means unlimited.

**Response**:
```json
{
    "history_count": 0, // total number of completed items in history
    "queue_count": 250, // total number of queued items
    "queue_loaded": 100, // number of queued items included in this response
    "queue_limit": 100, // effective display limit, 0 means unlimited
    "queue":{
      "id": "abc123",
      "url": "https://example.com/video",
      "title": "Video Title",
      "status": "downloading",
      "progress": 45.6,
      "speed": "2.5 MiB/s",
      "eta": "00:05:23",
      ...
    },
    ...
}
```

---

### POST /api/history/start
**Purpose**: Start one or more downloads in the queue.

**Body**:
```json
{
  "ids": ["<id1>", "<id2>", ...]
}
```

**Response**:
```json
{
  "<id1>": "started",
  "<id2>": "started",
  ...
}
```

**Error Responses**:
- `400 Bad Request` if `ids` is missing or not an array:
  ```json
  { "error": "ids is required and must be an array." }
  ```

**Notes**:
- Items must exist in the queue
- Sets `auto_start: true` for the specified items

---

### POST /api/history/pause
**Purpose**: Pause one or more downloads in the queue.

**Body**:
```json
{
  "ids": ["<id1>", "<id2>", ...]
}
```

**Response**:
```json
{
  "<id1>": "paused",
  "<id2>": "paused",
  ...
}
```

**Error Responses**:
- `400 Bad Request` if `ids` is missing or not an array:
  ```json
  { "error": "ids is required and must be an array." }
  ```

**Notes**:
- Items must exist in the queue
- Sets `auto_start: false` for the specified items

---

### POST /api/history/force-start
**Purpose**: Force one or more queued downloads through the scheduler hot path.

**Body**:
```json
{
  "ids": ["<id1>", "<id2>", ...]
}
```

**Notes**:
- Items must exist in the queue.
- Sets `auto_start: true` and bypasses worker and extractor limits.
- The global queue pause is still respected.

---

### POST /api/history/position
**Purpose**: Move one or more pending downloads to the front or back of the pending queue.

**Body**:
```json
{
  "ids": ["<id1>", "<id2>", ...],
  "position": "front"
}
```

**Notes**:
- Active downloads retain their current order.
- Front-positioned items are placed immediately after active downloads.
- `position` must be either `front` or `back`.

---

### POST /api/history/cancel
**Purpose**: Cancel one or more downloads and move them to history.

**Body**:
```json
{
  "ids": ["<id1>", "<id2>", ...]
}
```

**Response**:
```json
{
  "<id1>": "ok",
  "<id2>": "ok",
  ...
}
```

**Error Responses**:
- `400 Bad Request` if `ids` is missing or not an array:
  ```json
  { "error": "ids is required and must be an array." }
  ```

**Notes**:
- Items must exist in the queue
- Stops active downloads if they are currently running
- Returns `"requeueing"` for an item that is already stopping to be requeued.

---

### POST /api/history/{id}/requeue
**Purpose**: Move a download to the back of the queue and leave it paused.

**Path Parameter**:
- `id`: Unique ID of an item in the queue.

**Body**: None.

**Response** (`200 OK` when a waiting download has been moved and paused):
```json
{
  "status": "requeued"
}
```

**Response** (`202 Accepted` when an active attempt must stop first):
```json
{
  "status": "stopping"
}
```

**Error Responses**:
- `404 Not Found` if the item is not in the queue:
  ```json
  {
    "error": "Queued download not found.",
    "code": "NOT_FOUND"
  }
  ```

**Notes**:
- Active downloads are requeued after the current attempt stops and cleanup finishes.
- Sets `auto_start: false`. Use `POST /api/history/start` to start the item.
- If the attempt finishes with a file while stopping, both the file and its history entry are kept.

---

### POST /api/history/retry
**Purpose**: Remove history items and requeue them asynchronously.

**Body**:
```json
{
  "ids": ["<id1>", "<id2>"]
}
```

Or select all matching history items:

```json
{
  "status": "!finished,!skip"
}
```

**Response** (`202 Accepted`):
```json
{
  "status": "accepted",
  "count": 100
}
```
**Notes**:
- `count` is the number of items accepted for retry, not the number requeued.
- The server logs each item ID, title, and URL before deleting the history records.

---

### DELETE /api/history/{id}/archive
**Purpose**: Remove an item from archive file, allowing it to be re-downloaded.

**Path Parameter**:
- `id`: Item ID from the history.

**Response**:
```json
{ "message": "item '<title>' removed from '<archive_file>' archive." }
```
or an error:
```json
{ "error": "text" }
```

- `400 Bad Request` if archive is not configured or parameters are invalid.
- `404 Not Found` if the item or archive entry is not found.

---

### POST /api/history/{id}/archive
**Purpose**: Add item to the archive file preventing it from being downloaded.

**Path Parameter**:
- `id`: Item ID from the history.

**Response**:
```json
{ "message": "item '<archive_id>' archived in file '<archive_file>'." }
```
or an error:
```json
{ "error": "text" }
```

- `404 Not Found` if the item or archive file does not exist.
- `409 Conflict` if the item is already archived.

---

### POST /api/history/{id}/nfo
**Purpose**: Generate an NFO metadata file for a completed download.

**Path Parameter**:
- `id`: Item ID from the history.

**Body** (optional):
```json
{
  "type": "tv",
  "overwrite": false
}
```

**Body Parameters**:
- `type` (string, optional): NFO format type. Either `"tv"` or `"movie"`. Default: `"tv"`.
- `overwrite` (boolean, optional): Overwrite existing NFO file. Default: `false`.

**Response** (success):
```json
{
  "message": "NFO file created",
  "nfo_file": "/path/to/file.nfo"
}
```

**Response** (NFO already exists):
```json
{
  "error": "NFO file already exists."
}
```

**Error Responses**:
- `400 Bad Request` if:
  - Item has no downloaded file
  - `type` is not `"tv"` or `"movie"`
  - Failed to collect NFO data (e.g., invalid/no date)
- `404 Not Found` if the item or media file doesn't exist
- `409 Conflict` if NFO file already exists and `overwrite` is `false`
- `500 Internal Server Error` if failed to extract metadata from URL

**Notes**:
- Fetches fresh metadata from the source URL using yt-dlp
- Creates NFO file in the same directory as the media file with `.nfo` extension
- Requires a valid upload/release date in the metadata to create NFO
- The NFO format follows Kodi/Jellyfin/Emby compatible structure
- TV mode generates `<episodedetails>` XML
- Movie mode generates `<movie>` XML

---

### GET /api/archiver
**Purpose**: Read entries from the download archive associated with a preset.

**Query Parameters**:
- `preset` (required): Preset name.
- `ids` (optional): Comma-separated list of archive IDs to filter. If omitted, returns all entries.

**Response**:
```json
{
  "file": "/path/to/archive.log",
  "items": ["youtube ABC123", "vimeo XYZ789"],
  "count": 2
}
```
or an error:
```json
{ "error": "Preset '<name>' does not provide a download_archive." }
```

- `400 Bad Request` if `preset` is missing/invalid or the preset has no `download_archive`.

---

### POST /api/archiver
**Purpose**: Append archive IDs to the download archive resolved by a preset.

**Body**:
```json
{
  "preset": "<preset-name>",
  "items": ["youtube ABC123", "vimeo XYZ789"],
  "skip_check": false
}
```

**Response**:
```json
{
  "file": "/path/to/archive.log",
  "status": true,
  "items": ["youtube ABC123", "vimeo XYZ789"]
}
```
Notes:
- Returns `200 OK` if any new entries were added, `304 Not Modified` if no-op (all already present or invalid).
- `400 Bad Request` if `preset` is missing/invalid, the preset has no `download_archive`, or `items` is empty.

---

### DELETE /api/archiver
**Purpose**: Remove archive IDs from the download archive resolved by a preset.

**Body**:
```json
{
  "preset": "<preset-name>",
  "items": ["youtube ABC123", "vimeo XYZ789"]
}
```

**Response**:
```json
{
  "file": "/path/to/archive.log",
  "status": true,
  "items": ["youtube ABC123", "vimeo XYZ789"]
}
```
Notes:
- Returns `200 OK` if the archive file changed, `304 Not Modified` if it was unchanged.
- `400 Bad Request` if `preset` is missing/invalid, the preset has no `download_archive`, or `items` is empty.

---

### GET /api/tasks
**Purpose**: Retrieves the scheduled tasks.  

**Query Parameters**:
- `page` (optional): Page number (1-indexed). Default: `1`.
- `per_page` (optional): Items per page. Default: `config.default_pagination`.

**Response**:
```json
{
  "items": [
    {
      "id": 1,
      "name": "My Task",
      "url": "https://youtube.com/...",
      "timer": "5 */2 * * *",
      "cookies": "",
      "config": {},
      "template": "...",
      "folder": "...",
      "preset": "...",
      "ignore_conditions": ["123", "My Condition"],
      "auto_start": true,
      "handler_enabled": true,
      "enabled": true
    }
  ],
  "pagination": {
    "page": 1,
    "per_page": 50,
    "total": 1,
    "total_pages": 1,
    "has_next": false,
    "has_prev": false
  }
}
```

---

### POST /api/tasks
**Purpose**: Create one or more scheduled tasks.

**Body**: Single task object or array of task objects.

**Single task:**
```json
{
  "name": "My Task",
  "url": "https://youtube.com/...",
  "timer": "5 */2 * * *",
  "preset": "default",
  "folder": "",
  "template": "",
  "cli": "",
  "ignore_conditions": ["123", "My Condition"],
  "auto_start": true,
  "handler_enabled": true,
  "enabled": true
}
```

**Multiple tasks:**
```json
[
  {"name": "First Task", "url": "https://...", "timer": "0 12 * * *", "preset": "default"},
  {"url": "https://...", "folder": "custom/folder"},
  {"url": "https://...", "preset": "different-preset", "template": "%(title)s.%(ext)s"}
]
```

**Multi-URL Behavior:**
When providing an array, the first task must include all required fields. Subsequent tasks can omit all fields except `url`, which is required for each task. Which will be backfilled using the first task values. Except for two fields that are backfilled with special logic:

- `name`: Inferred from URL metadata, fallback: `task-{index}` if metadata is unavailable.
- `timer`: 
  - If no timer is provided in first task, timer will be disabled for all tasks.
  - If timer is provided in first task, be extended by adding 5min interval for each subsequent task (e.g., `5 */2 * * *`, `10 */2 * * *`, `15 */2 * * *`, etc.) to prevent simultaneous execution this extends to hours.

**Response (single task):**
```json
{
  "id": 1,
  "name": "My Task",
  "url": "https://youtube.com/...",
  "timer": "5 */2 * * *",
  "preset": "default",
  "folder": "",
  "template": "",
  "cli": "",
  "ignore_conditions": ["123", "My Condition"],
  "auto_start": true,
  "handler_enabled": true,
  "enabled": true
}
```

**Response (multiple tasks):**
```json
[
  {"id": 1, "name": "First Task", "url": "https://...", ...},
  ...
]
```

**Error Responses**:
- `400 Bad Request` - Invalid request body or validation error
- `409 Conflict` - Task with the same name already exists

---

### GET /api/tasks/{id}
**Purpose**: Retrieve a specific task by ID.

**Path Parameter**:
- `id`: Task ID.

**Response**:
```json
{
  "id": 1,
  "name": "My Task",
  "url": "https://youtube.com/...",
  "timer": "5 */2 * * *",
  "cookies": "",
  "config": {},
  "template": "...",
  "folder": "...",
  "preset": "...",
  "ignore_conditions": ["123", "My Condition"],
  "auto_start": true,
  "handler_enabled": true,
  "enabled": true
}
```

**Error Responses**:
- `400 Bad Request` - ID is missing
- `404 Not Found` - Task does not exist

---

### DELETE /api/tasks/{id}
**Purpose**: Delete a scheduled task by ID.

**Path Parameter**:
- `id`: Task ID.

**Response**:
```json
{
  "id": 1,
  "name": "Deleted Task",
  "url": "https://youtube.com/...",
  "timer": "5 */2 * * *",
  "cookies": "",
  "config": {},
  "template": "...",
  "folder": "...",
  "preset": "...",
  "auto_start": true,
  "handler_enabled": true,
  "enabled": true
}
```

**Error Responses**:
- `400 Bad Request` - ID is missing
- `404 Not Found` - Task does not exist

---

### PATCH /api/tasks/{id}
**Purpose**: Partially update a scheduled task.

**Path Parameter**:
- `id`: Task ID.

**Request Body**:
JSON object with fields to update:
```json
{
  "enabled": false,
  "timer": "0 */6 * * *",
  "ignore_conditions": ["*"]
}
```

**Notes**:
- Only include fields you want to update
- All fields are optional

**Response**: Returns the updated task object.

**Error Responses**:
- `400 Bad Request` - ID is missing, invalid JSON, or validation error
- `404 Not Found` - Task does not exist
- `409 Conflict` - Task name conflict

---

### PUT /api/tasks/{id}
**Purpose**: Replace an existing scheduled task.

**Path Parameter**:
- `id`: Task ID.

**Request Body**: Full task object:
```json
{
  "name": "Updated Task",
  "url": "https://youtube.com/...",
  "timer": "0 */6 * * *",
  "cookies": "",
  "config": {},
  "template": "...",
  "folder": "...",
  "preset": "...",
  "ignore_conditions": ["123", "My Condition"],
  "auto_start": true,
  "handler_enabled": true,
  "enabled": true
}
```

**Response**: Returns the updated task object.

**Error Responses**:
- `400 Bad Request` - ID is missing, invalid JSON, or validation error
- `404 Not Found` - Task does not exist
- `409 Conflict` - Task name conflict

---

### POST /api/tasks/inspect
**Purpose**: Preview which handler matches a URL and review the items it would queue without dispatching downloads.

**Body**:
```json
{
  "url": "https://example.com/feed",            // required, validated URL
  "preset": "news-preset",                     // optional preset override - In real scenarios, the preset come from the task.
  "handler": "GenericTaskHandler",              // optional explicit handler class name, in real scenarios, the handler is resolved automatically.
  "static_only": false,                         // optional, if true performs only can_handle check without extracting items (faster, lightweight)
  "resolve_ids": true                           // optional (default true), resolves real archive IDs per item via yt-dlp (slower)
}
```

**Notes**:
- When `static_only` is `true`, the endpoint only checks if a handler can process the URL using the `can_handle` method
- This is much faster and lighter than the full inspection which calls the handler's `extract` method
- Use `static_only: true` for quick validation checks (e.g., UI indicators)
- Use `static_only: false` (default) for full inspection with item extraction
- `resolve_ids` defaults to `true`. When enabled, the handler asks yt-dlp to identify each discovered item and check its archive status. This may take longer; set it to `false` to skip external yt-dlp resolution. Items that cannot be identified locally are returned with `archive_id: null`.

**Response (success with static_only: true)**:
```json
{
  "items": [],
  "metadata": {
    "matched": true,
    "handler": "GenericTaskHandler"
  }
}
```

**Response (success with static_only: false)**:
```json
{
  "matched": true,
  "handler": "GenericTaskHandler",
  "supported": true,
  "items": [
    {
      "url": "https://example.com/video/1",
      "title": "Example title",
      "archive_id": "generic 1",
      "is_archived": false,
      "thumbnail": "https://example.com/video-1.jpg",
      "metadata": {
        "source_id": "...",
        "source_name": "...",
        "source_handler": "GenericTaskHandler"
      }
    }
  ],
  "metadata": {
    "raw_count": 3
  }
}
```

- Returns `200 OK` when inspection succeeds.
- The `metadata` object is optional and may contain handler-specific keys.

**Response (failure)**:
```json
{
  "matched": false,
  "handler": null,
  "error": "No handler matched the supplied URL.",
  "message": "No handler matched the supplied URL.",
  "metadata": {
    "supported": true
  }
}
```

- Returns `400 Bad Request` when the handler cannot process the URL or inspection fails.
- When a handler is specified but does not support manual inspection, `supported` is `false` and the `message` explains the limitation.

---

### POST /api/tasks/{id}/mark
**Purpose**: Mark all entries associated with a scheduled task as downloaded.

**Path Parameter**:
- `id`: Task ID.

**Response**:
```json
{ "message": "..." }
```
or
```json
{ "error": "..." }
```

- `400 Bad Request` if id is missing or invalid.
- `404 Not Found` if the task does not exist.

---

### DELETE /api/tasks/{id}/mark
**Purpose**: Remove all entries associated with a scheduled task from the download archive, allowing them to be re-downloaded.

**Path Parameter**:
- `id`: Task ID.

**Response**:
```json
{ "message": "..." }
```
or
```json
{ "error": "..." }
```

- `400 Bad Request` if id is missing or invalid.
- `404 Not Found` if the task does not exist.

---

### POST /api/tasks/{id}/metadata
**Purpose**: Generate metadata files for a scheduled task, including NFO files, thumbnails, and JSON metadata compatible with media centers.

**Path Parameter**:
- `id`: Task ID.

**Response**:
```json
{
  "id": "channel_or_playlist_id",
  "id_type": "youtube|twitch|...",
  "title": "Channel/Playlist Title",
  "description": "Description text...",
  "uploader": "Uploader name",
  "tags": ["tag1", "tag2"],
  "year": 2024,
  "json_file": "path/to/Title [id].info.json",
  "nfo_file": "path/to/tvshow.nfo",
  "thumbnails": {
    "poster": "path/to/poster.jpg",
    "fanart": "path/to/fanart.jpg",
    "thumb": "path/to/thumb.jpg",
    "banner": "path/to/banner.jpg",
    "icon": "path/to/icon.jpg",
    "landscape": "path/to/landscape.jpg"
  }
}
```
or
```json
{ "error": "..." }
```

**Files Generated**:
- `tvshow.nfo` - NFO file for media center compatibility (Kodi, Jellyfin, Emby, etc.)
- `Title [id].info.json` - yt-dlp metadata file.
- `poster.jpg`, `fanart.jpg`, `thumb.jpg`, `banner.jpg`, `icon.jpg`, `landscape.jpg` - Thumbnail images (if available from the source)

**Notes**:
- This endpoint fetches metadata from the URL associated with the task
- Files are saved to the task's configured folder (or default download path)
- Existing files will be overwritten.
- Thumbnail images are only downloaded if available from the source.
- The NFO file follows the Kodi tvshow.nfo format

**Status Codes**:
- `200 OK` - Metadata generated successfully
- `400 Bad Request` - Missing task ID, invalid folder path, or failed to fetch metadata
- `404 Not Found` - Task does not exist

---

### GET /api/tasks/definitions/
**Purpose**: Retrieve task definitions.

**Query Parameters**:
- `include=definition` (optional) - Include the full definition object in response.
- `page` (optional): Page number (1-indexed). Default: `1`.
- `per_page` (optional): Items per page. Default: `config.default_pagination`.

**Response**:
```json
{
  "items": [
    {
      "id": 1,
      "name": "Task Definition Name",
      "priority": 0,
      "match_url": ["https://example.com/*"],
      "enabled": true,
      "definition": { ... }  // only if include=definition
    },
    ...
  ],
  "pagination": {
    "page": 1,
    "per_page": 50,
    "total": 1,
    "total_pages": 1,
    "has_next": false,
    "has_prev": false
  }
}
```

---

### POST /api/tasks/definitions/inspect
**Purpose**: Inspect a URL using exactly one saved task definition or a complete definition document.

**Body (saved definition)**:
```json
{
  "definition_id": 12,
  "url": "https://example.com/feed",
  "preset": "optional-preset",
  "resolve_ids": true
}
```

**Body (unsaved definition)**:
```json
{
  "document": {
    "name": "Example feed",
    "priority": 0,
    "match_url": ["https://example.com/*"],
    "enabled": true,
    "definition": {
      "engine": {
        "type": "http",
        "options": {
          "impersonate": "chrome",
          "curl_default_headers": true,
          "flaresolverr": false
        }
      },
      "request": {
        "method": "GET",
        "headers": {},
        "params": {}
      },
      "response": {
        "type": "html"
      },
      "parse": {
        "items": {
          "type": "css",
          "selector": ".feed-item",
          "fields": {
            "url": {
              "type": "css",
              "expression": "a",
              "attribute": "href"
            },
            "title": {
              "type": "css",
              "expression": "a",
              "attribute": "text"
            }
          }
        }
      }
    }
  },
  "url": "https://example.com/feed",
  "preset": "optional-preset",
  "resolve_ids": true
}
```

**Notes**:
- Provide exactly one of `definition_id` or `document`.
- `document` uses the same complete Task Definition object accepted by `POST /api/tasks/definitions/`.
- `url` must match one of the selected definition's `match_url` patterns.
- `preset` is optional and defaults to the configured default preset.
- `resolve_ids` is optional and defaults to `true`. When enabled, the handler asks yt-dlp to identify each discovered item and check its archive status. This may take longer; set it to `false` to skip external yt-dlp resolution. Items that cannot be identified locally are returned with `archive_id: null`.

**Response**: Returns the same inspection result as `POST /api/tasks/inspect`.
```json
{
  "matched": true,
  "handler": "GenericTaskHandler",
  "supported": true,
  "items": [
    {
      "url": "https://example.com/video/1",
      "title": "Example title",
      "archive_id": "generic 1",
      "is_archived": false,
      "thumbnail": null,
      "description": null,
      "metadata": {}
    },
    ...
  ]
}
```

**Error Responses**:
- `400 Bad Request` - Invalid body, both or neither definition selector supplied, URL mismatch, or extraction failure
- `404 Not Found` - Saved task definition does not exist
- `500 Internal Server Error` - Failed to load or inspect the definition

---

### GET /api/tasks/definitions/impersonate-targets
**Purpose**: List the HTTP client identities supported by the installed curl-cffi transport.

The `targets` list is empty when curl-cffi transport support is unavailable.

**Response**:
```json
{
  "targets": ["chrome", "safari", "firefox", ...]
}
```

---

### GET /api/tasks/definitions/{id}
**Purpose**: Retrieve a specific task definition by ID.

**Path Parameter**:
- `id`: Task definition ID.

**Response**:
```json
{
  "id": 1,
  "name": "Task Definition Name",
  "priority": 0,
  "match_url": ["https://example.com/*"],
  "enabled": true,
  "definition": {
    "parse": {
      "items": { ... }
    },
    "engine": {
      "type": "http",
      "options": { "impersonate": "chrome", "curl_default_headers": true, "flaresolverr": false }
    },
    "request": { ... },
    "response": { ... }
  }
}
```

- `400 Bad Request` if ID is missing.
- `404 Not Found` if the task definition doesn't exist.

---

### POST /api/tasks/definitions/
**Purpose**: Create a new task definition.

**Body**:
```json
{
  "name": "My Task Definition",
  "priority": 0,
  "match_url": ["https://example.com/*"],
  "enabled": true,
  "definition": {
    "parse": {
      "items": { ... }
    },
    "engine": { ... },
    "request": { ... },
    "response": { ... }
  }
}
```

**Response**:
```json
{
  "id": 1,
  "name": "My Task Definition",
  "priority": 0,
  "match_url": ["https://example.com/*"],
  "enabled": true,
  "definition": { ... }
}
```

- `201 Created` if successful.
- `400 Bad Request` if validation fails.

---

### PUT /api/tasks/definitions/{id}
**Purpose**: Replace an existing task definition.

**Path Parameter**:
- `id`: Task definition ID.

**Body**:
```json
{
  "name": "Updated Name",
  "priority": 10,
  "match_url": ["https://example.com/feed/*"],
  "enabled": false,
  "definition": {
    "parse": { ... },
    "engine": { ... },
    "request": { ... },
    "response": { ... }
  }
}
```

**Response**:
```json
{
  "id": 1,
  "name": "Updated Name",
  "priority": 10,
  "match_url": ["https://example.com/feed/*"],
  "enabled": false,
  "definition": { ... }
}
```

- `200 OK` if successful.
- `400 Bad Request` if ID is missing or validation fails.
- `404 Not Found` if the task definition doesn't exist.

---

### PATCH /api/tasks/definitions/{id}
**Purpose**: Partially update a task definition.

**Path Parameter**:
- `id`: Task definition ID.

**Body**:
```json
{
  "enabled": false,
  "priority": 10
}
```

Only include fields to update. Supported mutable fields are `name`, `priority`, `match_url`, `enabled`, and `definition`.
When supplied, `definition` is a complete nested Definition object rather than a deep partial update.

**Response**: Updated task definition object.

- `200 OK` if successful.
- `400 Bad Request` if ID is missing or validation fails.
- `404 Not Found` if the task definition doesn't exist.

---

### DELETE /api/tasks/definitions/{id}
**Purpose**: Delete a task definition.

**Path Parameter**:
- `id`: Task definition ID.

**Response**:
```json
{
  "id": 1,
  "name": "Deleted Definition",
  "priority": 0,
  "match_url": ["https://example.com/*"],
  "enabled": false,
  "definition": { ... }
}
```

- `200 OK` if successful.
- `400 Bad Request` if ID is missing.
- `404 Not Found` if the task definition doesn't exist.

---

### GET /api/playback/{media_id}
**Purpose**: Get the saved playback position for a download.

**Path Parameter**:
- `media_id` = The download's `_id`.

**Response**:
```json
{
  "position": 42.5
}
```

**Notes**:
- `position` is measured in seconds. Missing, expired, or cleared positions return `{"position": null}`.
- Positions are scoped to the authenticated user, or shared when authentication is disabled.

**Errors**:
- `401 UNAUTHORIZED` if authentication is enabled and no valid credentials are provided.

---

### PUT /api/playback/{media_id}
**Purpose**: Save or clear the current user's playback position.

**Path Parameter**:
- `media_id` = The download's `_id`.

**Body**:
```json
{
  "position": 42.5
}
```

**Response**:
```json
{
  "position": 42.5
}
```

**Notes**:
- `position` must be a finite nonnegative number of seconds, or `null` to clear progress after playback completes.
- Saved positions expire 24 hours after the last save.

**Errors**:
- `400 BAD_REQUEST` if the body is not a JSON object, `position` is missing, or its value is invalid.

---

### POST /api/player/open/{file}
**Purpose**: Open a local media file for playback.

**Path Parameter**:
- `file` = Relative path of the media file within `download_path`.

**Response**:
```json
{
  "player_id": "player-id",
  "media_url": "/api/player/media/resource-id/file",
  "generation": [2049, 12345, 1048576, 1700000000000000000, 1700000000000000000],
  "expires_in": 900,
  "title": "video",
  "mimetype": "video/x-matroska",
  "poster": "movies/video.jpg",
  "ffprobe": {
    "metadata": {"duration": "13", "format_name": "matroska"},
    "video": [{"index": 0, "codec_type": "video", "codec_name": "h264"}],
    "audio": [{"index": 4, "codec_type": "audio", "codec_name": "aac", "channels": 2, "channel_layout": "stereo", "tags": {"language": "en", "title": "English"}, "disposition": {"default": 1}}],
    "subtitle": [{"index": 7, "codec_type": "subtitle", "codec_name": "ass", "tags": {"language": "en", "title": "English"}}],
    "attachment": [{"index": 8, "codec_type": "attachment", "tags": {"mimetype": "font/ttf"}}],
    "is_video": true,
    "is_audio": true
  },
  "audio_stream_index": null,
  "subtitle_track_id": null,
  "audio_tracks": [
    {
      "stream_index": 4,
      "lang": "en",
      "name": "English",
      "codec": "aac",
      "channels": 2,
      "channel_layout": "stereo",
      "default": true
    }
  ],
  "subtitles": [
    {
      "id": "e7",
      "lang": "en",
      "name": "English",
      "source_format": "ass",
      "delivery_format": "ass",
      "renderer": "assjs",
      "url": "/api/player/media/resource-id/subtitles/e7"
    }
  ],
  "fonts": [
    {"id": "f8", "url": "/api/player/media/resource-id/fonts/f8"}
  ],
  "stream_url": "/api/player/media/resource-id/stream.m3u8?audio=auto&subtitle=off"
}
```

**Notes**:
- Media requests require an active player.
- `expires_in` is measured in seconds. Requests and refreshes extend this lifetime.
- `poster` is relative to `download_path`, or `null` when artwork is unavailable.
- Subtitle renderers are `native`, `assjs`, `bitmap` or `unsupported`. Bitmap and unsupported tracks have an empty `url`.
- Saved playback positions use `GET/PUT /api/playback/{media_id}`.

**Errors**:
- `400 INVALID` if the filename is invalid.
- `404 NOT_FOUND` if the file is missing.
- `409 CONFLICT` if the media changes during preparation.
- `410 EXPIRED` if the player expires during preparation.
- `503 UNAVAILABLE` if the service is unavailable or busy.
- `502 INTERNAL_ERROR` if metadata or playback preparation fails.

---

### PUT /api/player/leases/{id}
**Purpose**: Refresh a player, change tracks, or prepare an HLS stream at a playback position.

**Path Parameter**:
- `id` = The `player_id` returned by the open response.

**Body**:
```json
{
  "audio_stream_index": 4,
  "subtitle_track_id": "e7",
  "start": 42.5
}
```

**Body Parameters**:
- `audio_stream_index` = Absolute source audio stream index, or `null` to use the source's default audio.
- `subtitle_track_id` = Subtitle ID from the open response, or `null` to disable subtitles.
- `start` = Optional position in seconds. Accepts a number from `0` up to, but excluding, the source duration.

**Response**:
- Same shape as the open response. If you send `start`, `stream_url` includes a new `run` value.

**Notes**:
- Omitted fields retain their values. Send `{}` to refresh the lifetime without changing selections.

**Errors**:
- `400 INVALID` if the body, fields or tracks are invalid.
- `404 NOT_FOUND` if the player is missing or inaccessible.
- `409 CONFLICT` if the source generation changed.
- `410 EXPIRED` if the player expired.
- `503 UNAVAILABLE` if the player service is unavailable.

---

### DELETE /api/player/leases/{id}
**Purpose**: Close a player.

**Path Parameter**:
- `id` = The `player_id` returned by the open response.

**Response**:
- `204 No Content`.

**Notes**:
- Missing or inaccessible IDs return `204`.

---

### GET/HEAD /api/player/media/{resource}/file
**Purpose**: Deliver the original media file for direct playback.

**Path Parameter**:
- `resource` = Playback resource ID.

**Response**:
Original media bytes with the file's MIME type. Supports range, HEAD and conditional requests.

**Notes**:
- `Cache-Control: private, max-age=300`.

**Errors**:
- `404 NOT_FOUND` if the resource is missing or inaccessible.
- `409 CONFLICT` if the source generation changed.
- `410 EXPIRED` if the player expired.
- `503 UNAVAILABLE` if the player service is unavailable.

---

### GET /api/player/media/{resource}/stream.m3u8
**Purpose**: Return the current HLS playlist for the selected tracks.

**Path Parameter**:
- `resource` = Playback resource ID.

**Query Parameters**:
- `audio` = Absolute audio stream index, or `auto` to use the source's default audio (default: `auto`).
- `subtitle` = Subtitle ID from the open response, or `off` to disable subtitles (default: `off`).
- `run` = Playback run from `stream_url`. If omitted, the server uses a shared run that starts encoding at zero.

**Response**:
M3U8 text (`Content-Type: application/vnd.apple.mpegurl`).

**Notes**:
- Bitmap tracks use HLS burn-in; text tracks use their subtitle URLs.
- Segment lengths follow the encoder's cuts. The playlist updates as the server prepares segments.
- `Cache-Control: private, no-store`.

**Errors**:
- `400 INVALID` if a track selection is invalid or unsupported.
- `404 NOT_FOUND` if the resource is missing or inaccessible.
- `409 CONFLICT` if the source generation changed.
- `410 EXPIRED` if the player or playback run expired.
- `503 UNAVAILABLE` if the player service is unavailable.
- `502 INTERNAL_ERROR` if encoding fails.

---

### GET /api/player/media/{resource}/segments/{index}.ts
**Purpose**: Deliver an MPEG-TS segment for the selected tracks.

**Path Parameters**:
- `resource` = Playback resource ID.
- `index` = Segment sequence number from the playlist.

**Query Parameters**:
- `audio` = Absolute audio stream index, or `auto` (default: `auto`).
- `subtitle` = Subtitle ID from the open response, or `off` (default: `off`).
- `run` = Playback run from the segment URL.

**Response**:
MPEG-TS bytes (`Content-Type: video/mp2t`).

**Notes**:
- `Cache-Control: private, max-age=300`.

**Errors**:
- `400 INVALID` if a track selection is invalid or unsupported.
- `404 NOT_FOUND` if the resource or segment is unavailable.
- `409 CONFLICT` if the source generation changed.
- `410 EXPIRED` if the player or playback run expired.
- `503 UNAVAILABLE` if FFmpeg or the service is unavailable, or the server is busy.
- `502 INTERNAL_ERROR` if encoding fails.

---

### GET /api/player/media/{resource}/subtitles/{track}
**Purpose**: Deliver an external or embedded text subtitle track.

**Path Parameters**:
- `resource` = Playback resource ID.
- `track` = Subtitle ID from the open response.

**Response**:
- `text/vtt` for native text tracks.
- `text/x-ssa` for ASS tracks.

**Notes**:
- SRT tracks are delivered as WebVTT.
- `Cache-Control: private, max-age=300`.

**Errors**:
- `400 INVALID` if the track cannot be delivered as text or exceeds the size limit.
- `404 NOT_FOUND` if the resource or track is missing or inaccessible.
- `409 CONFLICT` if the source generation changed.
- `410 EXPIRED` if the player expired.
- `503 UNAVAILABLE` if FFmpeg or the service is unavailable, or the server is busy.
- `502 INTERNAL_ERROR` if extraction fails.

---

### GET /api/player/media/{resource}/fonts/{font}
**Purpose**: Deliver an embedded font for ASS subtitle rendering.

**Path Parameters**:
- `resource` = Playback resource ID.
- `font` = Font ID from the open response.

**Response**:
Font bytes (`Content-Type: font/ttf`). The `X-YTP-Font` response header contains:
```json
{
  "families": ["Example Font"],
  "weight": "400",
  "style": "normal"
}
```

**Notes**:
- `Cache-Control: private, max-age=300`.

**Errors**:
- `404 NOT_FOUND` if the resource or font is missing or inaccessible.
- `409 CONFLICT` if the source generation changed.
- `410 EXPIRED` if the player expired.
- `503 UNAVAILABLE` if FFmpeg or the service is unavailable, or the server is busy.
- `502 INTERNAL_ERROR` if extraction or font metadata parsing fails.

---

### GET /api/file/ffprobe/{file:.*}
**Purpose**: Return the `ffprobe` data for a local file.  

**Path Parameter**:
- `file` = Relative path to the file inside `download_path`.

**Response**:
```json
{
  "streams": [...],
  "format": { ... },
  ...
}
```

**Errors**:
- `503 FFPROBE_UNAVAILABLE` if `ffprobe` is not available on the system.

### GET /api/file/info/{file:.*}
**Purpose**: Get comprehensive file information including ffprobe data, MIME type, and sidecar files.  

**Path Parameter**:
- `file` = Relative path to the file inside `download_path`.

**Response**:
```json
{
  "title": "filename",
  "ffprobe": {
    "streams": [...],
    "format": { ... },
    ...
  },
  "mimetype": "video/mp4",
  "sidecar": {
    "subtitle": [
      {
        "file": "filename.xxx.ass",
        "lang": "xxx",
        "name": "ASS (0) - xxx"
      },
      ...
    ],
    "image": [],
    "text": []
  }
}
```

**Notes**:
- When `ffprobe` is not available on the system, the `ffprobe` field returns an empty object.

---

### GET /api/file/browser/{path:.*}
**Purpose**: Browse files and directories within the download path (if browser is enabled).  

**Path Parameter**:
- `path` = Relative path within the download directory (URL-encoded).

**Query Parameters**:
- `page` (optional): Page number (1-indexed). Default: `1`.
- `per_page` (optional): Items per page. Default: `config.default_pagination`, Max: `1000`.
- `sort_by` (optional): Sort field. Options: `name`, `size`, `date`, `type`. Default: `name`.
- `sort_order` (optional): Sort direction. Options: `asc`, `desc`. Default: `asc`.
- `search` (optional): Filter by filename (case-insensitive).

**Response**:
```json
{
  "path": "/some/path",
  "contents": [
    {
      "type": "file",
      "content_type": "video|subtitle|audio|image|text|metadata|dir|download",
      "name": "filename.mp4",
      "path": "/filename.mp4",
      "size": 123456789,
      "mime": "mime/type",
      "mtime": "2023-01-01T12:00:00Z",
      "ctime": "2023-01-01T12:00:00Z",
      "is_dir": true|false,
      "is_file": true|false,
      "is_symlink": true|false
    },
    {
      "type": "dir",
      "content_type": "dir",
      "name": "Season 2025",
      "path": "/Season 2025",
      ...
    }
  ],
  "pagination": {
    "page": 1,
    "per_page": 50,
    "total": 123,
    "total_pages": 3,
    "has_next": true,
    "has_prev": false
  }
}
```

**Examples**:
```bash
# Get first page of root directory
GET /api/file/browser/

# Get second page of videos folder, sorted by size descending
GET /api/file/browser/videos?page=2&sort_by=size&sort_order=desc

# Search for mp4 files
GET /api/file/browser/videos?search=mp4

# Sort by date, newest first
GET /api/file/browser/videos?sort_by=date&sort_order=desc
```

- Returns `403 Forbidden` if file browser is disabled.
- Returns `404 Not Found` if the path doesn't exist.
- Returns `400 Bad Request` if the path is not a directory.

---

### POST /api/file/actions
**Purpose**: Perform file browser actions on files or directories.

**Body**:
```json
[
  { "action": "rename", "path": "relative/path/file.ext", "new_name": "new_name.ext" },
  { "action": "delete", "path": "relative/path/file.ext" },
  { "action": "move", "path": "relative/path/file.ext", "new_path": "new/relative/path" },
  { "action": "directory", "path": "relative/path", "new_dir": "subdirectory" }
]
```

Actions and required fields:
- `rename`: `{ "action": "rename", "path": "...", "new_name": "<name>" }`. `new_name` must be a filename without path separators.
- `delete`: `{ "action": "delete", "path": "..." }`
- `move`: `{ "action": "move", "path": "...", "new_path": "<dir-relative-to-download_path>" }`
- `directory`: `{ "action": "directory", "path": "...", "new_dir": "<subdir/to/create>" }`

**Response**: 
```json
[
  { "path": "relative/path", "action": "rename", "ok": true },
  { "path": "relative/path", "action": "delete", "ok": true },
  ...
]
```

or an error:
```json
{ "error": "text" }
```

- `403 Forbidden` if browser actions are disabled.
- `400 Bad Request` for invalid actions or parameters.

---

### POST /api/file/download
**Purpose**: Prepare a ZIP download of selected files (and detected sidecars). Returns a short-lived token.

**Body**:
```json
[ "relative/path/file1.ext", "relative/path/file2.ext" ]
```

**Response**:
```json
{ "token": "<uuid>", "files": ["relative/path/file1.ext", "..."] }
```

- `400 Bad Request` if the body is not a JSON array or contains no valid files.

---

### GET /api/file/download/{token}
**Purpose**: Stream a ZIP file for the previously prepared download token.

**Path Parameter**:
- `token`: Token returned by POST `/api/file/download`.

**Response**:
- `200 OK` streaming response with `Content-Type: application/zip` and `Content-Disposition: attachment`.
- JSON error with `400 Bad Request` if the token is invalid/expired or no files available.

---

### GET /api/download/{filename}
**Purpose**: Serve downloaded files directly from the download path.

**Path Parameter**:
- `filename`: Relative path to the file within the download directory (URL-encoded).

**Response**:
- `200 OK` with file content and appropriate headers
- `302 Found` redirect if the file path needs normalization
- `404 Not Found` if the file doesn't exist

- **Error Responses**  

When an error occurs, responses follow a structure similar to:
```json
{ "error": "Description of the error"  }
```
with an appropriate HTTP status code.

---

### GET /api/toolbox/tools
**Purpose**: List the tools available for Toolbox jobs.

**Response**:
```json
{
  "items": [
    {
      "id": 1,
      "key": "tool.remux",
      "name": "Remux into MP4",
      "description": "Copy streams into MP4 without re-encoding.",
      "available": true,
      "reason": null,
      "supports_overwrite": true,
      "options_schema": {
        "additionalProperties": false,
        "properties": {},
        "title": "ToolboxOptions",
        "type": "object"
      }
    }
  ]
}
```

**Notes**:
- `options_schema` contains the tool's JSON Schema.
- `reason` explains why a tool is unavailable, or is `null`.

---

### GET /api/toolbox/definitions
**Purpose**: Retrieve custom Toolbox tool definitions.

**Query Parameters**:
- `page` (optional): Page number (1-indexed). Default: `1`.
- `per_page` (optional): Items per page (`1` to `1000`). Omit to use the server's pagination default.
- `include_defaults` (optional): When `true`, includes shipped tools in the results. Default: `false`.

**Response**:
```json
{
  "items": [
    {
      "id": 2,
      "name": "Extract FLAC",
      "description": "Save the first audio track as FLAC.",
      "default": false
    }
  ],
  "pagination": {
    "page": 1,
    "per_page": 50,
    "total": 1,
    "total_pages": 1,
    "has_next": false,
    "has_prev": false
  }
}
```

**Notes**:
- `default: true` identifies a shipped tool that cannot be modified or deleted.
- All `/api/toolbox/definitions` endpoints require authentication to be enabled and valid credentials.

**Error Responses**:
- `400 Bad Request` - Invalid pagination parameters.
- `401 Unauthorized` - Missing or invalid credentials.
- `403 Forbidden` - Authentication is disabled.

---

### GET /api/toolbox/definitions/{id}
**Purpose**: Retrieve a Toolbox tool definition by ID.

**Path Parameter**:
- `id`: Tool ID.

**Response**:
```json
{
  "id": 2,
  "key": "tool.extract.flac",
  "name": "Extract FLAC",
  "description": "Save the first audio track as FLAC.",
  "output_extension": ".flac",
  "supports_overwrite": false,
  "command": ["ffmpeg", "-nostdin", "-n", "-i", "{input}", "-map", "0:a:0", "{output}"],
  "env": {},
  "params": {},
  "default": false
}
```

**Error Responses**:
- `400 Bad Request` - Invalid tool ID.
- `404 Not Found` - Tool not found.

---

### POST /api/toolbox/definitions
**Purpose**: Create a custom Toolbox tool.

**Body**:
```json
{
  "key": "tool.extract.flac",
  "name": "Extract FLAC",
  "description": "Save the first audio track as FLAC.",
  "output_extension": ".flac",
  "supports_overwrite": false,
  "command": ["ffmpeg", "-nostdin", "-n", "-i", "{input}", "-map", "0:a:0", "{output}"],
  "env": {},
  "params": {}
}
```

**Body Parameters**:
- `key` (string, required): Unique key matching `^tool\.[a-z0-9]+(?:[._-][a-z0-9]+)*$`. Maximum: 128 characters.
- `name` (string, required): Tool name.
- `output_extension` (string or `null`, required): File extension such as `.flac`. Use `null` for no managed output.
- `command` (array, required): Executable followed by its arguments. `{output}` requires a non-null `output_extension`.
- `supports_overwrite` (boolean, optional): Default: `false`. Must be `false` when `output_extension` is `null`.

**Response**: `201 Created` with the [tool definition](#get-apitoolboxdefinitionsid) and its generated ID.

**Error Responses**:
- `400 Bad Request` - Invalid request body or validation error.
- `409 Conflict` - Tool key already exists.

---

### PUT /api/toolbox/definitions/{id}
**Purpose**: Replace a custom Toolbox tool definition.

**Path Parameter**:
- `id`: Tool ID.

**Body**: Full tool definition with its current `key`. See [POST /api/toolbox/definitions](#post-apitoolboxdefinitions).

**Notes**:
- Queued and running jobs keep the definition they were submitted with.

**Response**: `200 OK` with the updated [tool definition](#get-apitoolboxdefinitionsid).

**Error Responses**:
- `400 Bad Request` - Invalid tool ID, invalid request body, or validation error.
- `404 Not Found` - Tool not found.
- `409 Conflict` - Built in tool or the request changes the tool key.

---

### DELETE /api/toolbox/definitions/{id}
**Purpose**: Delete a custom Toolbox tool by ID.

**Path Parameter**:
- `id`: Tool ID.

**Response**: `204 No Content`.

**Notes**:
- Deleting a tool does not remove its jobs or output files.

**Error Responses**:
- `400 Bad Request` - Invalid tool ID.
- `404 Not Found` - Tool not found.
- `409 Conflict` - Shipped tools cannot be deleted.

---

### POST /api/toolbox/jobs
**Purpose**: Queue a tool operation on a local file.

**Body**:
```json
{
  "tool": 1,
  "file": "shows/episode.mp4",
  "record_id": "<uuid>",
  "extra": { "overwrite_source": true, "options": {} }
}
```

**Body Parameters**:
- `tool` (integer, required): Tool ID from [GET /api/toolbox/tools](#get-apitoolboxtools).
- `file` (string, required): File path relative to `download_path`.
- `record_id` (string or `null`, optional): Nonempty History item `_id`. Default: `null`. Unknown IDs are ignored.
- `extra.overwrite_source` (boolean, optional): Default: `true`. Ignored if the tool does not support overwrite.
- `extra.options` (object, optional): Tool parameters from `options_schema`. Default: `{}`.

**Response**: `202 Accepted` with the job object:
```json
{
  "id": 1,
  "tool": 1,
  "file": "shows/episode.mp4",
  "extra": { "overwrite_source": true, "options": {} },
  "status": "queued",
  "created_at": "2026-10-30T12:00:00+00:00",
  "started_at": null,
  "finished_at": null,
  "progress": null,
  "message": null,
  "result": null,
  "error": null,
  "error_code": null,
  "log": ""
}
```
- `status`: `queued`, `running`, `succeeded`, `skipped`, `failed`, `cancelled`, or `interrupted`.
- `created_at`, `started_at`, `finished_at`: ISO 8601 timestamps. `started_at` and `finished_at` are `null` until set.
- `progress`: Percentage from `0` to `100`, or `null` when indeterminate or skipped.
- `message`: Current status text or `null`.
- `result`: `{"outputs": [...]}` on success. Paths are relative to `download_path`. Tools with no managed output return `{"outputs": []}`.
- `error`, `error_code`: Failure message and code, or `null`.
- `log`: The last 16 KiB of stderr.

**Notes**:
- Download the resulting files through [GET /api/download/{filename}](#get-apidownloadfilename).

**Errors**:
- `400 Bad Request` for invalid request data.
- `404 Not Found` (`FILE_UNAVAILABLE`, `params.file`) if the source file is missing.
- `503 Service Unavailable` if the tool or job runner is unavailable.

---

### GET /api/toolbox/jobs
**Purpose**: Retrieve saved Toolbox jobs.

**Query Parameters**:
- `page` (optional): Page number (1-indexed). Default: `1`.
- `per_page` (optional): Items per page (`1` to `1000`).
- `status` (optional): Filter by one of the job status values listed above.

**Response**: An `items` array of [job objects](#post-apitoolboxjobs) with pagination:
```json
{
  "items": [
    // job objects as returned by the Toolbox job endpoints
  ],
  "pagination": {
    "page": 1,
    "per_page": 50,
    "total": 0,
    "total_pages": 1,
    "has_next": false,
    "has_prev": false
  }
}
```

**Notes**:
- Unfinished jobs become `interrupted` and are not resumed or retried.

**Errors**:
- `400 Bad Request` for invalid pagination or status parameters.

---

### GET /api/toolbox/jobs/{id}
**Purpose**: Retrieve a Toolbox job by ID.

**Path Parameters**:
- `id`: Job ID.

**Response**: `200 OK` with the [job object](#post-apitoolboxjobs).

**Errors**:
- `400 Bad Request` for an invalid job ID.
- `404 Not Found` if the job does not exist.

---

### POST /api/toolbox/jobs/{id}/cancel
**Purpose**: Cancel a queued job or request termination of a running job.

**Path Parameters**:
- `id`: Job ID.

**Response**: `200 OK` with the [job object](#post-apitoolboxjobs). The response can still report `running` while cancellation is pending.
Cancelling a finished job leaves its state unchanged.

**Errors**:
- `400 Bad Request` for an invalid job ID.
- `404 Not Found` if the job does not exist.

---

### DELETE /api/toolbox/jobs/{id}
**Purpose**: Delete a finished job record. Output files are kept.

**Path Parameters**:
- `id`: Job ID.

**Response**: `204 No Content`.

**Errors**:
- `400 Bad Request` for an invalid job ID.
- `404 Not Found` if the job does not exist.
- `409 Conflict` if the job is still queued or running.

---

### GET /api/random/background
**Purpose**: Get a random background image from configured backends.  

**Query Parameters**:
- `force=true` (optional) - Force fetch a new image instead of using cache.

**Response**:
Binary image data with appropriate headers

---

### GET /api/presets
**Purpose**: Retrieve available presets.

**Query Parameters**:
- `page` (optional): Page number (1-indexed). Default: `1`.
- `per_page` (optional): Items per page. Default: `config.default_pagination`.
- `sort` (optional): Comma-separated sort fields. Accepted values: `id`, `name`, `priority`, `default`, `created_at`, `updated_at`. Default: `priority,name`.
- `order` (optional): Comma-separated sort directions matching `sort`, or a single direction applied to every requested sort field. Accepted values: `asc`, `desc`. Default: `desc,asc`.
- `exclude_defaults` (optional): When `true`, excludes system presets from the results. Default: `false`.

**Response**:
```json
{
  "items": [
    {
      "id": 1,
      "name": "preset_name",
      "description": "...",
      "folder": "my_channel/foo",
      "template": "%(title)s.%(ext)s",
      "cookies": "...",
      "cli": "--write-subs --embed-subs",
      "default": true,
      "max_workers": 0,
      "actions": {}
    }
  ],
  "pagination": {
    "page": 1,
    "per_page": 50,
    "total": 1,
    "total_pages": 1,
    "has_next": false,
    "has_prev": false
  }
}
```

**Notes**:
- `default: true` indicates this is a system default preset (cannot be modified or deleted)

**Error Responses**:
- `400 Bad Request` - Invalid data was provided.

---

### GET /api/presets/{id}
**Purpose**: Retrieve a specific preset by ID.

**Path Parameter**:
- `id`: Preset ID.

**Response**:
```json
{
  "id": 1,
  "name": "preset_name",
  "description": "...",
  "folder": "my_channel/foo",
  "template": "%(title)s.%(ext)s",
  "cookies": "...",
  "cli": "--write-subs --embed-subs",
  "default": false,
  "max_workers": 1,
  "actions": {
    "after_download": [
      { "tool": 12, "options": { "LANGUAGE": "es" } },
      { "tool": 2, "options": {} }
    ]
  }
}
```

**Error Responses**:
- `400 Bad Request` - ID is missing
- `404 Not Found` - Preset not found

---

### POST /api/presets
**Purpose**: Create a new download preset.

**Body**:
```json
{
  "name": "My Preset",
  "description": "...",
  "folder": "my_channel/foo",
  "template": "%(title)s.%(ext)s",
  "cookies": "...",
  "cli": "--write-subs --embed-subs",
  "max_workers": 1,
  "actions": {
    "after_download": [
      { "tool": 12, "options": { "LANGUAGE": "es" } },
      { "tool": 2 }
    ]
  }
}
```

**Notes**:
- `max_workers` is an optional integer from `0` to `1000`. Values above `0` cap concurrent downloads using this preset.
- `actions` is optional and defaults to `{}`. Its only supported field is `after_download`, an ordered array.
- Each action requires an integer `tool` ID from [GET /api/toolbox/tools](#get-apitoolboxtools). Its `options` follow the tool's `options_schema` and default to `{}`.

**Response**:
```json
{
  "id": 1,
  "name": "My Preset",
  "description": "...",
  "folder": "my_channel/foo",
  "template": "%(title)s.%(ext)s",
  "cookies": "...",
  "cli": "--write-subs --embed-subs",
  "default": false,
  "max_workers": 1,
  "actions": {
    "after_download": [
      { "tool": 12, "options": { "LANGUAGE": "es" } },
      { "tool": 2, "options": {} }
    ]
  }
}
```

**Error Responses**:
- `400 Bad Request` - Invalid request body or validation error

---

### PATCH /api/presets/{id}
**Purpose**: Partially update a preset.

**Path Parameter**:
- `id`: Preset ID.

**Body**:
```json
{
  "description": "Updated description",
  "cli": "--write-subs --embed-subs --format best",
  "max_workers": 0,
  "actions": {}
}
```

**Notes**:
- Only include fields you want to update
- All fields are optional
- Set `max_workers` to `0` to clear the preset limit.
- If the body includes `actions`, it replaces the entire saved `actions` object. Use `{}` to clear it.
- Default presets cannot be modified

**Response**: Returns the updated preset object.

**Error Responses**:
- `400 Bad Request` - ID is missing, invalid JSON, validation error, or attempting to modify default preset
- `404 Not Found` - Preset not found
- `409 Conflict` - Preset name conflict

---

### PUT /api/presets/{id}
**Purpose**: Replace an existing preset.

**Path Parameter**:
- `id`: Preset ID.

**Body**: Full preset object:
```json
{
  "name": "Updated Preset",
  "description": "...",
  "folder": "my_channel/foo",
  "template": "%(title)s.%(ext)s",
  "cookies": "...",
  "cli": "--write-subs --embed-subs",
  "max_workers": 2,
  "actions": {}
}
```

**Notes**:
- Set `max_workers` to `0` to clear the preset limit.
- If the body omits `actions`, the saved actions stay in place. Use `{}` to clear them.
- Default presets cannot be modified

**Response**: Returns the updated preset object.

**Error Responses**:
- `400 Bad Request` - ID is missing, invalid JSON, validation error, or attempting to modify default preset
- `404 Not Found` - Preset not found
- `409 Conflict` - Preset name conflict

---

### DELETE /api/presets/{id}
**Purpose**: Delete a preset by ID.

**Path Parameter**:
- `id`: Preset ID.

**Response**: Returns the deleted preset object.

**Error Responses**:
- `400 Bad Request` - ID is missing or attempting to delete default preset
- `404 Not Found` - Preset not found

---

### GET /api/dl_fields/
**Purpose**: Retrieve download fields with pagination.

**Query Parameters**:
- `page` (optional): Page number (1-indexed). Default: `1`.
- `per_page` (optional): Items per page. Default: `config.default_pagination`.

**Response**:
```json
{
  "items": [
    { "id": 1, "name": "...", "description": "...", "field": "...", "kind": "text", "order": 0, "value": "", "extras": {} }
  ],
  "pagination": {
    "page": 1,
    "per_page": 50,
    "total": 1,
    "total_pages": 1,
    "has_next": false,
    "has_prev": false
  }
}
```

---

### POST /api/dl_fields/
**Purpose**: Create a new download field.

**Body**:
```json
{
  "name": "Title",
  "description": "...",
  "field": "title",
  "kind": "text",
  "order": 0,
  "value": "",
  "icon": "fa-solid fa-tag",
  "extras": {}
}
```

**Response**:
```json
{ "id": 1, "name": "Title", "description": "...", "field": "title", "kind": "text", "order": 0, "value": "", "icon": "fa-solid fa-tag", "extras": {} }
```

---

### GET /api/dl_fields/{id}
**Purpose**: Retrieve a single download field by ID.

**Path Parameter**:
- `id`: Download field ID.

**Response**:
```json
{ "id": 1, "name": "Title", "description": "...", "field": "title", "kind": "text", "order": 0, "value": "", "icon": "fa-solid fa-tag", "extras": {} }
```

---

### PATCH /api/dl_fields/{id}
**Purpose**: Partially update a download field.

**Path Parameter**:
- `id`: Download field ID.

**Body**:
```json
{ "description": "Updated description", "order": 1 }
```

**Response**: Updated download field object.

---

### PUT /api/dl_fields/{id}
**Purpose**: Replace a download field.

**Path Parameter**:
- `id`: Download field ID.

**Body**:
```json
{
  "name": "Title",
  "description": "...",
  "field": "title",
  "kind": "text",
  "order": 0,
  "value": "",
  "icon": "fa-solid fa-tag",
  "extras": {}
}
```

**Response**: Updated download field object.

---

### DELETE /api/dl_fields/{id}
**Purpose**: Delete a download field by ID.

**Path Parameter**:
- `id`: Download field ID.

**Response**:
```json
{ 
  "id": 1, 
  "name": "Title", 
  "description": "...", 
  "field": "title", 
  "kind": "text",   
  "order": 0, 
  "value": "", 
  "icon": "fa-solid fa-tag", 
  "extras": {} 
}
```

---

### GET /api/settings/
**Purpose**: Retrieve all settings groups.

**Response**:
```json
{
  "retries": {
    "values": { "attempts": 3, "delay": 60, "fresh": false },
    "sources": { "attempts": "environment", "delay": "database", "fresh": "default" }
  }
}
```

---

### GET /api/settings/{group}
**Purpose**: Retrieve a settings group.

**Path Parameter**:
- `group`: `retries`.

**Response**: Settings group object from [GET /api/settings/](#get-apisettings).

**Error Responses**:
- `404 Not Found` - Settings group not found.

---

### PATCH /api/settings/{group}
**Purpose**: Partially update a settings group.

**Path Parameter**:
- `group`: `retries`.

**Body**:
```json
{ "delay": 300, "fresh": true }
```

**Body Parameters**:
- `attempts` (nonnegative integer, optional): Default: `0`.
- `delay` (nonnegative integer, optional): Seconds. Default: `0`.
- `fresh` (boolean, optional): Default: `false`.

**Response**: Updated settings group.

**Error Responses**:
- `400 Bad Request` - Invalid value, unknown field or field with source `environment`.
- `404 Not Found` - Settings group not found.

---

### GET /api/retries/
**Purpose**: Retrieve retry rules with pagination.

**Query Parameters**:
- `page` (optional): Page number (1-indexed). Default: `1`.
- `per_page` (optional): Items per page, `1` to `1000`. Default: `config.default_pagination`, halved if above `50`.

**Response**:
```json
{
  "items": [
    {
      "id": 5,
      "name": "Temporary server error",
      "description": "",
      "extractor": "",
      "pattern": "HTTP Error 50[234]",
      "regex": true,
      "delays": [60, 300, 900],
      "attempts": null,
      "fresh": null,
      "priority": 0,
      "enabled": true,
      "conditions": [{ "id": 2, "name": "Fallback" }]
    }
  ],
  "pagination": {
    "page": 1,
    "per_page": 50,
    "total": 1,
    "total_pages": 1,
    "has_next": false,
    "has_prev": false
  }
}
```

---

### POST /api/retries/
**Purpose**: Create a new retry rule.

**Body**:
```json
{
  "name": "Temporary server error",
  "pattern": "HTTP Error 50[234]",
  "regex": true,
  "delays": [60, 300, 900]
}
```

**Body Parameters**:
- `name` (string, required): Unique, nonblank name.
- `pattern` (string, required): Nonblank text or a valid regular expression when `regex` is `true`.
- `description`, `extractor` (string, optional): Default: `""`.
- `regex` (boolean, optional): Default: `false`.
- `delays` (array of nonnegative integers, optional): Seconds. Default: `[]`.
- `attempts` (nonnegative integer or `null`, optional): Default: `null`.
- `fresh` (boolean or `null`, optional): Default: `null`.
- `priority` (integer, optional): Default: `0`.
- `enabled` (boolean, optional): Default: `true`.

**Response**: Created retry rule object.

**Error Responses**:
- `400 Bad Request` - Invalid request body or validation error:
  ```json
  {
    "error": "Invalid retry request.",
    "code": "VALIDATION_FAILED",
    "detail": [{ "loc": ["pattern"], "msg": "Value error, Invalid regular expression.", "type": "value_error" }]
  }
  ```
- `409 Conflict` - Retry rule name already exists.

---

### POST /api/retries/test
**Purpose**: Test a pattern, saved rules or a draft against an error.

**Body (pattern)**:
```json
{
  "error": "HTTP Error 503",
  "extractor": "example",
  "match": { "pattern": "HTTP Error 50[234]", "regex": true, "extractor": "example" }
}
```

**Response (pattern)**:
```json
{ "status": true }
```

**Body (saved rules or draft)**:
```json
{
  "extractor": "example",
  "error": "HTTP Error 503",
  "attempt": 2,
  "rule": { "id": 5, "name": "Temporary server error", "pattern": "HTTP Error 503", "delays": [60, 300] }
}
```

**Body Parameters**:
- `error` (string, required): Nonempty error message.
- `extractor` (string, optional): Default: `""`.
- `match` (object, pattern test only): Required `pattern` string, optional `regex` (default: `false`) and `extractor` (default: `""`). Omit `attempt` and `rule`.
- `attempt` (positive integer, optional): Default: `1`.
- `rule` (object or `null`, optional): [Retry rule](#post-apiretries) with optional `id`. Default: `null`.

**Response**:
```json
{
  "rule": { "id": 5, "name": "Temporary server error" },
  "condition": { "id": 2, "name": "Fallback" },
  "priority": 0,
  "status": "eligible",
  "attempt": 2,
  "limit": 3,
  "delay": 300,
  "fresh": false,
  "retry_at": null
}
```

**Notes**:
- `status`: `disabled`, `unmatched`, `exhausted` or `eligible`.
- `rule`, `rule.id` and `condition` can be `null`.

**Error Responses**:
- `400 Bad Request` - Invalid sample or draft.

---

### GET /api/retries/{id}
**Purpose**: Retrieve a retry rule by ID.

**Path Parameter**:
- `id`: Retry rule ID.

**Response**: Retry rule object.

**Error Responses**:
- `404 Not Found` - Retry rule not found:
  ```json
  { "error": "Retry rule not found.", "code": "NOT_FOUND" }
  ```

---

### PATCH /api/retries/{id}
**Purpose**: Partially update a retry rule.

**Path Parameter**:
- `id`: Retry rule ID.

**Body**:
```json
{ "enabled": false, "priority": 10 }
```

**Response**: Updated retry rule object.

**Error Responses**:
- `400 Bad Request` - Invalid request body or validation error.
- `404 Not Found` - Retry rule not found.
- `409 Conflict` - Retry rule name already exists.

---

### PUT /api/retries/{id}
**Purpose**: Replace a retry rule.

**Path Parameter**:
- `id`: Retry rule ID.

**Body**: Full retry rule object. See [POST /api/retries/](#post-apiretries).

**Response**: Updated retry rule object.

**Error Responses**:
- `400 Bad Request` - Invalid request body or validation error.
- `404 Not Found` - Retry rule not found.
- `409 Conflict` - Retry rule name already exists.

---

### DELETE /api/retries/{id}
**Purpose**: Delete a retry rule by ID.

**Path Parameter**:
- `id`: Retry rule ID.

**Response**: Deleted retry rule object.

**Error Responses**:
- `404 Not Found` - Retry rule not found.
- `409 Conflict` - Retry rule in use:
  ```json
  {
    "error": "Unlink or reassign the conditions before deleting this rule.",
    "code": "CONFLICT",
    "conditions": [{ "id": 2, "name": "Fallback" }]
  }
  ```

---

### GET /api/conditions/
**Purpose**: Retrieve download conditions with pagination.

**Query Parameters**:
- `page` (optional): Page number (1-indexed). Default: `1`.
- `per_page` (optional): Items per page. Default: `config.default_pagination`.

**Response**:
```json
{
  "items": [
    {
      "id": 2,
      "name": "Fallback",
      "filter": "retry_attempt = 2",
      "retry_rules": [5],
      "cli": "--socket-timeout 30",
      "extras": {},
      "enabled": true,
      "priority": 10,
      "description": ""
    }
  ],
  "pagination": {
    "page": 1,
    "per_page": 50,
    "total": 1,
    "total_pages": 1,
    "has_next": false,
    "has_prev": false
  }
}
```

---

### POST /api/conditions/
**Purpose**: Create a new download condition.

**Body**:
```json
{
  "name": "Use proxy for region locked content",
  "filter": "availability = 'needs_auth' & channel_id = 'channel_id'",
  "cli": "--proxy http://myproxy.com:8080",
  "retry_rules": [],
  "extras": {},
  "enabled": true,
  "priority": 10,
  "description": "Apply proxy for region-locked videos"
}
```

**Body Parameters**:
- `priority` (nonnegative integer, optional): Default: `0`.
- `extras.set_preset` (string, optional): Existing preset name.
- `extras.set_cookies` (string, optional): Netscape-format cookie file contents.
- `retry_rules` (optional): Array of unique [retry rule IDs](#get-apiretries). Default: `[]` on creation, unchanged on update.

**Response**: Created condition object.

**Error Responses**:
- `400 Bad Request` - Invalid condition, duplicate or unknown retry rule ID.

---

### POST /api/conditions/test
**Purpose**: Evaluate a condition against a URL or an offline retry sample.

**Body (URL)**:
```json
{ "url": "https://example.com/video", "condition": "duration > 600", "preset": "default" }
```

**Response (URL)**:
```json
{ "status": true, "condition": "duration > 600", "data": { "duration": 720, "extractor": "example" } }
```

**Body (retry sample)**:
```json
{
  "condition": "retry_attempt = 2",
  "retry_attempt": 2,
  "retry_limit": 3,
  "retry_rule": "Temporary server error",
  "retry_error": "HTTP Error 503",
  "extractor": "example"
}
```

**Notes**:
- A retry sample requires `condition` and at least one of `retry_attempt`, `retry_limit`, `retry_rule` or `retry_error`.
- `retry_attempt` (positive integer) and `retry_limit` (nonnegative integer) default to `1`.
- `retry_rule`, `retry_error`, `url` and `extractor` default to `""`.

**Response (retry sample)**:
```json
{
  "status": true,
  "condition": "retry_attempt = 2",
  "data": { "retry_attempt": 2, "retry_limit": 3, "retry_rule": "Temporary server error", "extractor": "example" }
}
```

**Error Responses**:
- `400 Bad Request` - Invalid body, missing fields, no data for the URL or filter evaluation failed.
- `500 Internal Server Error` - Extraction failed.

---

### GET /api/conditions/{id}
**Purpose**: Retrieve a condition by ID.

**Path Parameter**:
- `id`: Condition ID.

**Response**: Condition object.

---

### PATCH /api/conditions/{id}
**Purpose**: Partially update a condition.

**Path Parameter**:
- `id`: Condition ID.

**Body**:
```json
{ "enabled": false, "priority": 5, "retry_rules": [] }
```

**Response**: Updated condition object.

---

### PUT /api/conditions/{id}
**Purpose**: Replace a condition.

**Path Parameter**:
- `id`: Condition ID.

**Body**: Full condition object. See [POST /api/conditions/](#post-apiconditions).

**Response**: Updated condition object.

---

### DELETE /api/conditions/{id}
**Purpose**: Delete a condition by ID.

**Path Parameter**:
- `id`: Condition ID.

**Response**: Deleted condition object.

---

### GET /api/logs
**Purpose**: Retrieve recent application logs (if file logging is enabled).  

**Query Parameters**:
- `offset=<number>` (optional, default: 0) - Number of log entries to skip.
- `limit=<number>` (optional, default: 100, max: 150) - Number of log entries to return.

**Response**:
```json
{
  "logs": [
    {
      "id": "<uuid>",
      "datetime": "2026-05-18T12:00:00.000+00:00",
      "level": "error",
      "levelno": 40,
      "logger": "ytptube",
      "message": "Failed to download 'Example Video'.",
      "exception": {
        "type": "ValueError",
        "message": "bad",
        "file": "/app/features/downloads/runtime/queue_manager.py",
        "line": 123,
        "stack": [
          {
            "path": "/app/features/downloads/runtime/queue_manager.py",
            "file": "queue_manager.py",
            "module": "queue_manager",
            "function": "start",
            "line": 123
          }
        ]
      },
      "source": {
        "path": "/app/features/downloads/runtime/queue_manager.py",
        "file": "queue_manager.py",
        "module": "queue_manager",
        "function": "start",
        "line": 123
      },
      "fields": {
        "download": {
          "download_id": "abc123",
          "media_id": "video-id",
          "title": "Example Video",
          "url": "https://example.test/video",
          "preset": "default",
          "status": "error",
          "has_cookies": false
        }
      }
    }
  ],
  "offset": 0,
  "limit": 100,
  "next_offset": 100,
  "end_is_reached": false
}
```
- Returns `404 Not Found` if file logging is not enabled.

---

### GET /api/logs/stream
**Purpose**: Stream live log lines via Server-Sent Events (SSE).  

**Response**:
- `Content-Type: text/event-stream`
- Emits `log_lines` events with a log line payload.

**Event Payload**:
```json
{
  "id": "<uuid>",
  "datetime": "2026-05-18T12:00:00.000+00:00",
  "level": "error",
  "levelno": 40,
  "logger": "ytptube",
  "message": "Failed to download 'Example Video'.",
  "exception": {
    "type": "ValueError",
    "message": "bad",
    "file": "/app/features/downloads/runtime/queue_manager.py",
    "line": 123,
    "stack": [
      {
        "path": "/app/features/downloads/runtime/queue_manager.py",
        "file": "queue_manager.py",
        "module": "queue_manager",
        "function": "start",
        "line": 123
      }
    ]
  },
  "source": {
    "path": "/app/features/downloads/runtime/queue_manager.py",
    "file": "queue_manager.py",
    "module": "queue_manager",
    "function": "start",
    "line": 123
  },
  "fields": {
    "download": {
      "download_id": "abc123",
      "media_id": "video-id",
      "title": "Example Video",
      "url": "https://example.test/video",
      "preset": "default",
      "status": "error",
      "has_cookies": false
    }
  }
}
```

- Returns `404 Not Found` if file logging is not enabled or the log file is missing.

---

### GET /api/logs/level
**Purpose**: Read the active runtime log level.

**Response**:
```json
{
  "conf": "info",
  "active": "info",
  "levels": ["debug", "info", "warning", "error"]
}
```

---

### POST /api/logs/level/{level}
**Purpose**: Change the active runtime log level.

**Path Parameter**:
- `level`: One of `debug`, `info`, `warning`, `error`.

**Response**:
- `204 No Content` on success.

---

### GET /api/notifications/
**Purpose**: Retrieve notification targets with pagination.

**Query Parameters**:
- `page` (optional): Page number (1-indexed). Default: `1`.
- `per_page` (optional): Items per page. Default: `config.default_pagination`.

**Response**:
```json
{
  "items": [
    {
      "id": 1,
      "name": "My Webhook",
      "on": ["item_completed"],
      "presets": ["default"],
      "enabled": true,
      "request": {
        "type": "json",
        "method": "POST",
        "url": "https://example.com/webhook",
        "data_key": "data",
        "headers": [{ "key": "Authorization", "value": "Bearer ..." }]
      }
    }
  ],
  "pagination": {
    "page": 1,
    "per_page": 50,
    "total": 1,
    "total_pages": 1,
    "has_next": false,
    "has_prev": false
  }
}
```

**Notes**:
- Empty `on` and `presets` arrays mean all events/presets.
- `request.method` supports `POST` and `PUT`.
- `request.type` supports `json` and `form`.
- IDs are integer values generated by the database.

---

### GET /api/notifications/events/
**Purpose**: Retrieve allowed notification event names.

**Response**:
```json
{ "events": ["item_added", "item_completed", "log_error", "test"] }
```

---

### POST /api/notifications/
**Purpose**: Create a notification target.

**Body**:
```json
{
  "name": "My Webhook",
  "on": ["item_completed"],
  "presets": ["default"],
  "enabled": true,
  "request": {
    "type": "json",
    "method": "POST",
    "url": "https://example.com/webhook",
    "data_key": "data",
    "headers": [{ "key": "Authorization", "value": "Bearer ..." }]
  }
}
```

**Response**: Created notification target.

---

### GET /api/notifications/{id}
**Purpose**: Retrieve a notification target by ID.

**Path Parameter**:
- `id`: Notification target ID.

**Response**: Notification target object.

---

### PATCH /api/notifications/{id}
**Purpose**: Partially update a notification target.

**Path Parameter**:
- `id`: Notification target ID.

**Body**:
```json
{ "enabled": false }
```

**Response**: Updated notification target.

---

### PUT /api/notifications/{id}
**Purpose**: Replace a notification target.

**Path Parameter**:
- `id`: Notification target ID.

**Body**: Full notification target object.

**Response**: Updated notification target.

---

### DELETE /api/notifications/{id}
**Purpose**: Delete a notification target.

**Path Parameter**:
- `id`: Notification target ID.

**Response**: Deleted notification target.

---

### POST /api/yt-dlp/archive_id/
**Purpose**: Get the archive ID for a given URLs.
**Body**: Array of URLs.
```json
[
    "https://youtube.com/...",
    "https://..."
}
```

**Response**:
```json
[
  {
    "index": "index_of_the_url_in_request_array",
    "url": "the_url",
    "id": "the_video_id_or_null_if_not_found",
    "ie_key": "the_extractor_key_or_null_if_not_found",
    "archive_id": "the_archive_id_or_null_if_not_found",
    "error": "error_message_if_any_or_null"
  },
  ...
]
```

or an error:
```json
{
  "error": "text"
}
```

- If the body is not a valid JSON array, returns `400 Bad Request`.

---

### POST /api/notifications/test
**Purpose**: Triggers a test notification event to all configured targets.  

**Response**:
```json
{}
```

---

### GET /api/yt-dlp/options
**Purpose**: Get the current yt-dlp CLI options as a JSON object.

**Response**: JSON object with yt-dlp options and metadata.

---

### GET /api/system/configuration
**Purpose**: Retrieve system configuration.

**Response**:
```json
{
  "app": {
    "ytdlp_version": "2026.12.12",
    "ytdlp_channel": "master",
    "ytdlp_revision": "abcdef1234567890abcdef1234567890abcdef12"
  },
  "presets": [...],
  "dl_fields": [...],
  "paused": false,
  "history_count": 150
}
```

**Notes**:
- `ytdlp_channel` and `ytdlp_revision` are empty strings when the installer has no record of those values.

---

### GET /api/system/folders
**Purpose**: List child directories for a given relative path within the download directory.

**Query Parameters**:
- `path=<relative-path>` (optional, default: root) - Relative path within the download directory.

**Response**:
```json
{
  "path": "videos",
  "folders": ["archive", "shorts", "2024"]
}
```

**Notes**:
- Results are cached server-side for a short time.
- Non-existent paths return an empty folder list.

---

### GET /api/system/diagnostics
**Purpose**: View system information.

**Response**:
```json
{
  "status": "error",
  "generated_at": 1713000000,
  "summary": {
    "total": 10,
    "pass": 5,
    "fail": 2,
    "warn": 1,
    "skip": 2,
    "required_failed": 2
  },
  "runtime": {
    "app_version": "1.0.0",
    "app_branch": "main",
    "app_commit_sha": "abcdef12",
    "app_build_date": "20260526",
    "started": 1712999900,
    "uptime_seconds": 100,
    "platform": "linux",
    "platform_release": "6.8.0",
    "platform_machine": "x86_64",
    "python_version": "3.13.1",
    "python_minimum": "3.13",
    "is_native": false,
    "console_enabled": false
  },
  "requirements": {
    "python": {
      "current": "3.13.1",
      "required": "3.13",
      "supported": true,
      "note": ""
    }
  },
  "stats": {
    "enabled": true,
    "window_seconds": 3600,
    "sample_count": 10,
    "summary": {
      "averages": {
        "process_cpu_percent": 12.5,
        "system_cpu_percent": 30.1,
        "memory_percent": 48.2,
        "rss_mb": 256.4
      },
      "max": {
        "process_cpu_percent": 42.5,
        "system_cpu_percent": 70.1,
        "memory_percent": 55.2,
        "rss_mb": 320.8
      }
    },
    "bottlenecks": {
      "status": "ok",
      "window_samples": 10,
      "averages": {
        "process_cpu_percent": 12.5,
        "system_cpu_percent": 30.1,
        "memory_percent": 48.2
      },
      "bottlenecks": []
    }
  },
  "checks": []
}
```

**Notes**:
- Unexpected collection errors are returned as an `error`.
- `stats.enabled` is `false` when `YTP_MONITOR_ENABLED` is disabled. When enabled, diagnostics includes one-hour aggregate stats and bottleneck analysis when available.

---

### GET /api/system/limits
**Purpose**: Get the system limits.

**Response**:
```json
{
  "downloads": {
    "paused": false,
    "global": {
      "limit": 20,
      "active": 3,
      "available": 17,
      "live_active": 1,
      "queued": 8
    },
    "per_extractor": {
      "default_limit": 2,
      "items": [
        {
          "name": "youtube",
          "limit": 3,
          "source": "env_override",
          "active": 2,
          "queued": 4,
          "available": 1
        }
      ]
    }
  },
  "extraction": {
    "concurrency": 4,
    "timeout_seconds": 70,
    "info_cache_ttl_seconds": 10800
  },
  "live": {
    "prevent_premiere": true,
    "premiere_buffer_minutes": 5
  }
}
```

**Notes**:
- `downloads.global` counts only non-live downloads against the worker limit.
- `downloads.global.live_active` is reported separately because live downloads bypass the global and per-extractor worker limits.
- `downloads.per_extractor.items[*].source` is `default` unless an override was provided through `YTP_MAX_WORKERS_FOR_<EXTRACTOR>`.

---

### GET /api/stats/latest
**Purpose**: Current resource snapshot and app state. Requires `YTP_MONITOR_ENABLED=true`.

**Response**:
```json
{
  "ts": 1719900000.0,
  "process_cpu_percent": 34.2,
  "system_cpu_percent": 61.0,
  "cpu_limit": 4.0,
  "effective_cpu_count": 4.0,
  "rss_mb": 812.5,
  "uss_mb": 620.0,
  "vms_mb": 1234.0,
  "memory_percent": 58.2,
  "cgroup_memory": {
    "available": true,
    "usage_mb": 1234.0,
    "working_set_mb": 980.0,
    "limit_mb": 4096.0,
    "usage_percent": 30.1,
    "working_set_percent": 23.9
  },
  "process_read_bps": 4915200.0,
  "process_write_bps": 86245376.0,
  "process_io_available": true,
  "disk_read_bps": 12697600.0,
  "disk_write_bps": 93061120.0,
  "disk_usage": {
    "/downloads": {
      "label": "Downloads",
      "role": "downloads",
      "total_gb": 500.0,
      "used_gb": 320.0,
      "free_gb": 180.0,
      "used_percent": 64.0
    }
  },
  "network_recv_bps": 1024000.0,
  "network_sent_bps": 512000.0,
  "threads": 18,
  "open_files": 124,
  "connections": 5,
  "children": [
    {
      "pid": 12345,
      "name": "python",
      "display_name": "download-a1b2c3: Example video",
      "cmdline": "python -m app.main",
      "status": "running",
      "cpu_percent": 180.0,
      "rss_mb": 420.0,
      "threads": 12,
      "thread_names": ["python", "status-updates"]
    }
  ],
  "children_count": 1,
  "active_jobs": 3,
  "queued_jobs": 18,
  "is_paused": false,
  "uptime_seconds": 15600.0
}
```

**Error Responses**:
- `403 Forbidden` if monitoring is disabled.


**Notes**:
- `cgroup_memory` is only populated in Docker/Linux containers; `available` is `false` otherwise.
- `cpu_limit` is the container CPU limit as a core count; `null` if running without limits.
- `process_cpu_percent` is normalized against `effective_cpu_count` (e.g. 200% usage on 4 CPUs shows as 50%).

---

### GET /api/stats/history
**Purpose**: Time-series resource data for graphs. Requires `YTP_MONITOR_ENABLED=true`.

**Query Parameters**:
- `range` (optional): Time range suffix - `30s`, `5m`, `1h`, `30m` (default). Also accepts raw seconds.

**Response**:
```json
[
  {
    "ts": 1719900000.0,
    "process_cpu_percent": 34.2,
    "system_cpu_percent": 61.0,
    "rss_mb": 812.5,
    "uss_mb": 620.0,
    "memory_percent": 58.2,
    "process_read_bps": 4915200.0,
    "process_write_bps": 86245376.0,
    "disk_read_bps": 12697600.0,
    "disk_write_bps": 93061120.0,
    "network_recv_bps": 1024000.0,
    "network_sent_bps": 512000.0,
    "threads": 18,
    "open_files": 124,
    "connections": 5,
    "active_jobs": 3,
    "queued_jobs": 18,
    "is_paused": 0,
    "children_count": 1
  }
]
```

**Error Responses**:
- `403 Forbidden` if monitoring is disabled.

**Notes**:
- Returns up to 900 samples. Use `range` to limit the window.
- Falls back to the persistent stats database when in-memory history is thin.
- Process fields in history have the same process-tree semantics as `/api/stats/latest`.

---

### GET /api/stats/bottlenecks
**Purpose**: Analyzes recent samples and returns human-readable diagnosis. Requires `YTP_MONITOR_ENABLED=true`.

**Response**:
```json
{
  "status": "attention",
  "window_samples": 30,
  "averages": {
    "process_cpu_percent": 82.0,
    "system_cpu_percent": 74.0,
    "memory_percent": 55.0,
    "process_read_mbps": 4.7,
    "process_write_mbps": 82.3,
    "disk_read_mbps": 12.1,
    "disk_write_mbps": 91.0,
    "network_recv_mbps": 1.0,
    "network_sent_mbps": 0.5,
    "active_jobs": 3.0
  },
  "bottlenecks": [
    {
      "type": "cpu",
      "level": "warning",
      "summary": "App CPU usage is high.",
      "details": "Average app CPU usage was 82% over the last 30 samples. 3 active downloads were running."
    },
    {
      "type": "process_io_write",
      "level": "warning",
      "summary": "The app appears to be write I/O bound.",
      "details": "App write rate averaged 82.3 MB/s while CPU averaged 82.0%."
    }
  ]
}
```

**Possible Bottleneck Types**:
| Type               | Threshold                   | Meaning                                              |
| ------------------ | --------------------------- | ---------------------------------------------------- |
| `cpu`              | Process-tree CPU ≥ 80%      | CPU-bound; `warning` at 80%, `critical` at 95%       |
| `memory`           | Memory ≥ 80%                | Memory pressure; `warning` at 80%, `critical` at 90% |
| `process_io_write` | Write ≥ 20 MB/s + CPU < 60% | Write I/O bound                                      |
| `process_io_read`  | Read ≥ 20 MB/s + CPU < 60%  | Read I/O bound                                       |
| `disk_write`       | System disk write ≥ 50 MB/s | High system disk throughput (info)                   |
| `disk_read`        | System disk read ≥ 50 MB/s  | High system disk throughput (info)                   |
| `network_download` | Receive ≥ 50 MB/s           | High network throughput (info)                       |
| `network_upload`   | Send ≥ 50 MB/s              | High network throughput (info)                       |

**Error Responses**:
- `403 Forbidden` if monitoring is disabled.

**Notes**:
- Analyzes the last 5 minutes of samples.
- `status` is `ok` when no bottlenecks are found, `attention` when one or more exist, `unknown` when there is not enough data.
- Averages are computed over the last 30 samples.

---

### GET /api/stats/stream
**Purpose**: Server-Sent Events stream of resource samples. Requires `YTP_MONITOR_ENABLED=true`.

**Response**: `Content-Type: text/event-stream`

Each new sample is pushed as:
```
event: sample
data: {"ts": 1719900000.0, "process_cpu_percent": 34.2, ...}
```

Bottleneck analysis is emitted when the diagnosis changes from the last result:
```
event: bottleneck
data: {"status": "attention", "window_samples": 30, "averages": {...}, "bottlenecks": [...]}
```

Heartbeats are sent every 15 seconds:
```
: keepalive
```

On initial connection, the latest sample is sent immediately so the client has data without waiting for the next tick.

**Error Responses**:
- `403 Forbidden` if monitoring is disabled.

**Notes**:
- Use `EventSource` in the browser to consume this stream.
- Samples arrive at the configured `YTP_MONITOR_INTERVAL` cadence.
- The connection is kept alive indefinitely; clients should handle reconnection on disconnect.

---

### POST /api/system/terminal
**Purpose**: Start a yt-dlp terminal session. Requires `YTP_CONSOLE_ENABLED=true`.

**Body**:
```json
{
  "command": "--help"
}
```

**Response**:
```json
{
  "session_id": "3a8c5f7e2d3b4a8f9c0d1e2f3a4b5c6d",
  "command": "--help",
  "status": "starting",
  "created_at": 1713000000.0,
  "started_at": 1713000000.0,
  "finished_at": null,
  "expires_at": null,
  "exit_code": null,
  "last_sequence": 0
}
```

**Notes**:
- Starts the command in an application-owned background task.
- Only one active terminal session is allowed at a time.
- The command continues running if the frontend disconnects or reloads.

- `403 Forbidden` if console is disabled.
- `400 Bad Request` if the request body is invalid.
- `409 Conflict` if another terminal session is already active.

---

### GET /api/system/terminal
**Purpose**: List recent terminal sessions.

**Response**:
```json
{
  "items": [
    {
      "session_id": "3a8c5f7e2d3b4a8f9c0d1e2f3a4b5c6d",
      "command": "--help",
      "status": "completed",
      "created_at": 1713000000.0,
      "started_at": 1713000000.0,
      "finished_at": 1713000004.0,
      "expires_at": 1713086404.0,
      "available_until": 1713086404.0,
      "exit_code": 0,
      "last_sequence": 15
    }
  ]
}
```

**Notes**:
- Expired sessions are removed automatically later.

- `403 Forbidden` if console is disabled.

---

### GET /api/system/terminal/active
**Purpose**: Return the currently active terminal session metadata, or `null` if no session is active.

**Response**:
```json
null
```
or
```json
{
  "session_id": "3a8c5f7e2d3b4a8f9c0d1e2f3a4b5c6d",
  "command": "--help",
  "status": "running",
  "created_at": 1713000000.0,
  "started_at": 1713000000.0,
  "finished_at": null,
  "expires_at": null,
  "exit_code": null,
  "last_sequence": 12
}
```

- `403 Forbidden` if console is disabled.

---

### GET /api/system/terminal/{session_id}
**Purpose**: Return metadata for a specific terminal session.

**Response**:
```json
{
  "session_id": "3a8c5f7e2d3b4a8f9c0d1e2f3a4b5c6d",
  "command": "--help",
  "status": "completed",
  "created_at": 1713000000.0,
  "started_at": 1713000000.0,
  "finished_at": 1713000004.0,
  "expires_at": 1713086404.0,
  "exit_code": 0,
  "last_sequence": 15
}
```

- `403 Forbidden` if console is disabled.
- `404 Not Found` if the session does not exist or has already expired.

---

### DELETE /api/system/terminal/{session_id}
**Purpose**: Request cancellation for the active terminal session.

**Response**:
```json
{
  "message": "Terminal session cancellation requested.",
  "session_id": "3a8c5f7e2d3b4a8f9c0d1e2f3a4b5c6d"
}
```

**Notes**:
- This only applies to the currently active session.
- Cancelled sessions are marked as `interrupted`.

- `403 Forbidden` if console is disabled.
- `404 Not Found` if the session does not exist or has already expired.
- `409 Conflict` if the session exists but is no longer active.

---

### GET /api/system/terminal/{session_id}/stream
**Purpose**: Replay a terminal session transcript over SSE and tail live output when the session is still running.

**Query Parameters**:
- `since` (optional): Resume after the provided integer event id.

**Headers**:
- `Last-Event-ID` (optional): Resume after the provided integer event id.

If both `since` and `Last-Event-ID` are present, the larger value is used.

**Response**:
- `Content-Type: text/event-stream`
- Replays transcript events with monotonic integer SSE `id` values.
- Emits `output` events for stdout/stderr and a final `close` event when available.

**Event Payloads**:
```json
{ "type": "stdout", "line": "<output line>" }
```
```json
{ "exitcode": 0 }
```

- `403 Forbidden` if console is disabled.
- `400 Bad Request` if the replay cursor is invalid.
- `404 Not Found` if the session does not exist or has already expired.

---

### POST /api/system/pause
**Purpose**: Pause all non-active downloads in the queue.

**Response**:
```json
{ "message": "Non-active downloads have been paused." }
```

- `200 OK` if downloads were successfully paused.
- `406 Not Acceptable` if downloads are already paused.

---

### POST /api/system/resume
**Purpose**: Resume all paused downloads in the queue.

**Response**:
```json
{ "message": "Resumed all downloads." }
```

- `200 OK` if downloads were successfully resumed.
- `406 Not Acceptable` if downloads are not paused.

---

### POST /api/system/shutdown
**Purpose**: Gracefully shut down the application (native mode only).

**Response**:
```json
{ "message": "The application shutting down." }
```

- `400 Bad Request` if not running in native mode.

---

### POST /api/system/check-updates
**Purpose**: Manually trigger a check for application updates from GitHub releases.

**Response**:
```json
{
  "status": "update_available",
  "current_version": "v1.0.14",
  "new_version": "v1.0.15"
}
```

**Status values**:
- `disabled`: Update checking is disabled in configuration
- `up_to_date`: No updates available
- `update_available`: New version is available
- `error`: Error occurred during check (HTTP error, network issue, etc.)

- `400 Bad Request` if update checking is disabled in configuration (`check_for_updates: false`).
- `new_version` will be `null` when status is `up_to_date`, `disabled`, or `error`.
- The check runs synchronously and returns the result immediately.
- Results are also stored in config and pushed to frontend via WebSocket.

---

### GET /api/dev/loop
**Purpose**: Development-only. Show event loop details and running tasks.

**Response**:
```json
{ "total_tasks": 1, "loop": "...", "tasks": [ { "task": "...", "stack": ["..."] } ] }
```

- `403 Forbidden` if not in development mode.

---

### GET /api/dev/pip
**Purpose**: Development-only. Return installed versions for configured pip packages.

**Response**:
```json
{ "package": "version-or-null", "...": null }
```

---

### GET /api/docs/{file}
**Purpose**: Serve documentation files.

**Path Parameter**:
- `file`: Allowed root file or nested path: `README.md`, `FAQ.md`, `API.md`, `SECURITY.md`, `CONTRIBUTING.md`, `docs/README.md`,
  `docs/features.md`, `docs/authentication.md`, `docs/native-builds.md`, `docs/task-definitions.md`, `docs/media-handlers.md`,
  `docs/brand/banner.png`, `sc_short.jpg`, or `sc_simple.jpg`.

**Response**:
- File content with appropriate `Content-Type` header (text/markdown for .md, image/jpeg for .jpg, etc.)
- `Cache-Control: no-store`

or an error:
```json
{ "error": "Doc file not found." }
```

- `404 Not Found` if the file is not in the allowed list.
- `404 Not Found` for unknown, absolute, or traversal paths.

---

## WebSocket API

### Connection

**Endpoint**: `/ws` (or `{base_path}/ws` if base_path is configured)

The WebSocket API provides real-time bidirectional communication between the client and server for download queue management and status updates.

**Connection Details**:
- Protocol: WebSocket (ws:// or wss://)
- Heartbeat: 10-second interval
- Auto-reconnect: Client should implement reconnection logic

**Example Connection**:
```javascript
const ws = new WebSocket('ws://localhost:8080/ws');
ws.onopen = () => console.log('Connected');
ws.onmessage = (event) => {
  const message = JSON.parse(event.data);
  console.log('Event:', message.event, 'Data:', message.data);
};
```

---

### Authentication

Same-origin WebSocket connections can use the session cookie. For a frontend on another origin, request a ticket from `POST /api/auth/ws-ticket`, then pass it to the backend:

```text
POST https://frontend.example/api/auth/ws-ticket
GET  wss://backend.example/ws?ticket=ytp_ws_...
```

Tickets expire shortly and can be used once. WebSocket connections also accept API keys.

**Query parameter**

```text
ws://localhost:8080/ws?apikey=ytp_<key>
```

---

### Message Format

All WebSocket messages use JSON format with `event` and `data` fields:

**Client -> Server**:
```json
{
  "event": "event_name",
  "data": { /* payload */ }
}
```

**Server -> Client**:
```json
{
  "event": "event_name",
  "data": { /* Event object */ }
}
```

---

### Client Events (Client -> Server)

These events can be sent by the client to control downloads and queue operations.

#### `add_url`

Add a new URL to the download queue.

**Request**:
```json
{
  "event": "add_url",
  "data": {
    "url": "https://youtube.com/watch?v=...",
    "preset": "default",
    "folder": "my_channel/foo",
    "template": "%(title)s.%(ext)s",
    "cookies": "...",
    "cli": "--write-subs --embed-subs",
    "auto_start": true
  }
}
```

**Required Fields**:
- `url` - The video URL to download

**Optional Fields**:
- `preset` - Preset name to use
- `folder` - Output folder relative to download_path
- `template` - Filename template
- `cookies` - Authentication cookies (Netscape format)
- `cli` - Additional yt-dlp CLI arguments
- `auto_start` - Whether to auto-start the download (default: true)

**Response Events**:
- `item_status` - Item added successfully
- `log_error` - Error adding URL

---

#### `item_cancel`

Cancel an active or pending download.

**Request**:
```json
{
  "event": "item_cancel",
  "data": "item_id"
}
```

**Required**: Item ID (string)

**Response Events**:
- `item_cancelled` - Item cancelled successfully
- `log_error` - Error cancelling item

---

#### `item_delete`

Delete a download item and optionally remove its files.

**Request**:
```json
{
  "event": "item_delete",
  "data": {
    "id": "item_id",
    "remove_file": true
  }
}
```

**Required Fields**:
- `id` - The item ID to delete

**Optional Fields**:
- `remove_file` - Whether to delete downloaded files (default: false)

**Response Events**:
- `item_deleted` - Item deleted successfully
- `log_error` - Error deleting item

---

#### `item_start`

Start one or more paused download items.

**Request** (single item):
```json
{
  "event": "item_start",
  "data": "item_id"
}
```

**Request** (multiple items):
```json
{
  "event": "item_start",
  "data": ["item_id1", "item_id2", "item_id3"]
}
```

**Required**: Item ID(s) - string or array of strings

**Response Events**:
- `item_updated` - Items started successfully
- `log_error` - Error starting items

---

#### `item_pause`

Pause one or more active download items.

**Request** (single item):
```json
{
  "event": "item_pause",
  "data": "item_id"
}
```

**Request** (multiple items):
```json
{
  "event": "item_pause",
  "data": ["item_id1", "item_id2", "item_id3"]
}
```

**Required**: Item ID(s) - string or array of strings

**Response Events**:
- `item_updated` - Items paused successfully
- `log_error` - Error pausing items

---

### Server Events (Server -> Client)

These events are emitted by the server and sent to connected WebSocket clients.

#### Connection Events

##### `config_update`

Emitted when system configuration changes (presets, tasks, conditions, etc.).

**Event**:
```json
{
  "event": "config_update",
  "data": {
    "feature": "presets|tasks|conditions|notifications|dl_fields|settings|retries",
    "action": "create|update|delete",
    "data": { /* Updated object */ }
  }
}
```

---

##### `connected`

Emitted when a client successfully connects to the WebSocket.

**Event**:
```json
{
  "event": "connected",
  "data": {
    "sid": "session_id",
    "timestamp": 1234567890.123
  }
}
```

---

#### Logging Events

##### `log_info`

Informational log message.

**Event**:
```json
{
  "event": "log_info",
  "data": {
    "title": "Info Title",
    "message": "Informational message",
    "timestamp": 1234567890.123
  }
}
```

---

##### `log_success`

Success log message.

**Event**:
```json
{
  "event": "log_success",
  "data": {
    "title": "Success Title",
    "message": "Operation completed successfully",
    "timestamp": 1234567890.123
  }
}
```

---

##### `log_warning`

Warning log message.

**Event**:
```json
{
  "event": "log_warning",
  "data": {
    "title": "Warning Title",
    "message": "Warning message",
    "timestamp": 1234567890.123
  }
}
```

---

##### `log_error`

Error log message.

**Event**:
```json
{
  "event": "log_error",
  "data": {
    "title": "Error Title",
    "message": "Error details",
    "timestamp": 1234567890.123
  }
}
```

---

#### Download Queue Events

##### `item_added`

Emitted when a new item is added to the download queue.

**Event**:
```json
{
  "event": "item_added",
  "data": {
    "id": "abc123",
    "url": "https://example.com/video",
    "title": "Video Title",
    "status": "pending",
    "preset": "default",
    ...
  }
}
```

---

##### `item_updated`

Emitted when a download item's status or progress updates (high-frequency event).

**Event**:
```json
{
  "event": "item_updated",
  "data": {
    "id": "abc123",
    "status": "downloading",
    "progress": 45.6,
    "speed": "2.5 MiB/s",
    "eta": "00:05:23",
    ...
  }
}
```

---

##### `item_cancelled`

Emitted when a download is cancelled.

**Event**:
```json
{
  "event": "item_cancelled",
  "data": {
    "id": "abc123",
    "status": "cancelled",
    ...
  }
}
```

---

##### `item_deleted`

Emitted when a download item is deleted from the queue or history.

**Event**:
```json
{
  "event": "item_deleted",
  "data": {
    "id": "abc123"
  }
}
```

---

##### `item_bulk_deleted`

Emitted when multiple items are cleared in bulk operation.

**Event**:
```json
{
  "event": "item_bulk_deleted",
  "data": {
    "count": 10001,
    "status": "finished,skip",
    "ids": ["id1", "id2", "..."]  // optional, included when clear is driven by explicit ids
  }
}
```

---

##### `item_moved`

Emitted when a download item is moved between queue and history.

**Event**:
```json
{
  "event": "item_moved",
  "data": {
    "id": "abc123",
    "from": "queue",
    "to": "history"
  }
}
```

---

##### `item_status`

Emitted with status updates for specific operations.

**Event**:
```json
{
  "event": "item_status",
  "data": {
    "id": "abc123",
    "status": "queued",
    "message": "Item added to queue",
    ...
  }
}
```

---

##### `paused`

Emitted when the download queue is paused.

**Event**:
```json
{
  "event": "paused",
  "data": {
    "paused": true,
    "at": 1234567890.123
  }
}
```

---

##### `resumed`

Emitted when the download queue is resumed.

**Event**:
```json
{
  "event": "resumed",
  "data": {
    "paused": false,
    "at": 1234567890.123
  }
}
```

---

#### Toolbox Events

##### `toolbox_job`

Emitted when a Toolbox job changes state or reports progress. `data` contains the [job object](#post-apitoolboxjobs).

```json
{
  "event": "toolbox_job",
  "data": {
    // job object as returned by the Toolbox job endpoints
  }
}
```

---

## Error Responses

All endpoints use the standardized error response format documented in [Global Notes](#global-notes). Every error 
response includes an English `error` fallback and a stable `code` for programmatic handling.

**Example - validation error:**
```json
{
  "error": "Failed to validate preset.",
  "code": "VALIDATION_FAILED",
  "params": { "resource": "api.resources.preset" },
  "detail": [
    { "loc": ["name"], "msg": "Field required", "type": "missing" }
  ]
}
```

**Example - not found:**
```json
{
  "error": "Preset not found",
  "code": "NOT_FOUND",
  "params": { "resource": "api.resources.preset" }
}
```

**Example - invalid input with dynamic detail:**
```json
{
  "error": "Failed to parse command options for yt-dlp. 'No such option: --max'.",
  "code": "INVALID",
  "params": { "field": "api.fields.args" },
  "detail": "No such option: --max"
}
```

See the [error code table](#error-responses) in Global Notes for the full list of codes and their expected params.

---
