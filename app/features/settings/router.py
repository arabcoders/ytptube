from aiohttp import web
from pydantic import ValidationError

from app.features.core.schemas import CEAction, CEFeature, ConfigEvent
from app.features.core.utils import api_error_response, format_validation_errors
from app.features.settings.service import Settings
from app.library.Events import EventBus, Events
from app.library.router import route


@route("GET", "api/settings/", name="settings_list")
async def settings_list() -> web.Response:
    return web.json_response(await Settings.get_instance().get_all())


@route("GET", "api/settings/{group}/", name="settings_get")
async def settings_get(request: web.Request) -> web.Response:
    try:
        group = await Settings.get_instance().get_group(request.match_info["group"])
    except KeyError:
        return api_error_response("Settings group not found.", code="NOT_FOUND", status=web.HTTPNotFound.status_code)
    return web.json_response(group)


@route("PATCH", "api/settings/{group}/", name="settings_patch")
async def settings_patch(request: web.Request, notify: EventBus) -> web.Response:
    name = request.match_info["group"]
    try:
        changes = await request.json()
    except ValueError:
        changes = None
    if not isinstance(changes, dict):
        return api_error_response("Expected a JSON object.", code="BAD_REQUEST", status=web.HTTPBadRequest.status_code)

    try:
        result = await Settings.get_instance().update_group(name, changes)
    except KeyError:
        return api_error_response("Settings group not found.", code="NOT_FOUND", status=web.HTTPNotFound.status_code)
    except ValidationError as exc:
        return api_error_response(
            "Failed to validate settings.",
            code="VALIDATION_FAILED",
            status=web.HTTPBadRequest.status_code,
            detail=format_validation_errors(exc),
        )

    if changes:
        notify.emit(
            Events.CONFIG_UPDATE,
            data=ConfigEvent(feature=CEFeature.SETTINGS, action=CEAction.UPDATE, data={"group": name, **result}),
        )
    return web.json_response(result)
