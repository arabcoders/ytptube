from aiohttp import web
from aiohttp.web import Request, Response
from pydantic import ValidationError
from sqlalchemy.exc import IntegrityError

from app.features.core.schemas import CEAction, CEFeature, ConfigEvent
from app.features.core.utils import api_error_response, format_validation_errors, normalize_pagination
from app.features.retries.repository import RuleInUseError
from app.features.retries.schemas import SQLITE_MAX, PatternTest, Preview
from app.features.retries.service import Retries
from app.library.Events import EventBus, Events
from app.library.router import route


def _invalid(exc: ValueError) -> Response:
    detail = format_validation_errors(exc) if isinstance(exc, ValidationError) else str(exc)
    return api_error_response("Invalid retry request.", code="VALIDATION_FAILED", status=400, detail=detail)


def _missing() -> Response:
    return api_error_response("Retry rule not found.", code="NOT_FOUND", status=404)


@route("GET", "api/retries/", name="retries_list")
async def retries_list(request: Request) -> Response:
    try:
        page, per_page = normalize_pagination(request)
    except ValueError as exc:
        return _invalid(exc)
    return web.json_response(await Retries.get_instance().repo.list_paginated(page, per_page))


@route("GET", r"api/retries/{id:\d+}", name="retry_get")
async def retry_get(request: Request) -> Response:
    rule_id = int(request.match_info["id"])
    if rule_id > SQLITE_MAX:
        return _missing()
    item = await Retries.get_instance().repo.get(rule_id)
    return web.json_response(item) if item else _missing()


@route("POST", "api/retries/", name="retry_add")
@route("PATCH", r"api/retries/{id:\d+}", name="retry_patch")
@route("PUT", r"api/retries/{id:\d+}", name="retry_update")
@route("DELETE", r"api/retries/{id:\d+}", name="retry_delete")
async def retry_write(request: Request, notify: EventBus) -> Response:
    repo = Retries.get_instance().repo
    rule_id = int(request.match_info["id"]) if "id" in request.match_info else None
    if rule_id is not None and rule_id > SQLITE_MAX:
        return _missing()
    try:
        if request.method == "DELETE" and rule_id is not None:
            item = await repo.delete(rule_id)
            action = CEAction.DELETE
        else:
            data = await request.json()
            if not isinstance(data, dict):
                return api_error_response("Expected a JSON object.", code="BAD_REQUEST", status=400)
            item = await repo.save(data, rule_id, partial=request.method == "PATCH")
            action = CEAction.CREATE if rule_id is None else CEAction.UPDATE
    except ValueError as exc:
        return _invalid(exc)
    except RuleInUseError as exc:
        return api_error_response(str(exc), code="CONFLICT", status=409, extra={"conditions": exc.conditions})
    except IntegrityError:
        if request.method == "DELETE":
            return api_error_response("Retry rule is in use.", code="CONFLICT", status=409)
        return api_error_response(
            "Retry rule name already exists.",
            code="CONFLICT",
            status=409,
            detail=[{"loc": ["name"], "msg": "Name already exists.", "type": "value_error"}],
        )
    if not item:
        return _missing()
    notify.emit(Events.CONFIG_UPDATE, data=ConfigEvent(feature=CEFeature.RETRIES, action=action, data=item))
    return web.json_response(item)


@route("POST", "api/retries/test/", name="retry_test")
async def retry_test(request: Request) -> Response:
    try:
        data = await request.json()
        if isinstance(data, dict) and "match" in data:
            test = PatternTest.model_validate(data)
            return web.json_response({"status": test.match.matches(test.extractor, test.error)})
        sample = Preview.model_validate(data)
    except ValueError as exc:
        return _invalid(exc)
    policy = await Retries.get_instance().policy()
    if draft := sample.rule:
        policy.rules = [rule for rule in policy.rules if rule.id != draft.id]
        policy.rules.append(draft)
    result = policy.match(sample.extractor, sample.error, sample.attempt)
    condition = await result.condition(sample.extractor, sample.error)
    return web.json_response(
        {
            **result.summary(),
            "priority": result.rule.priority if result.rule else 0,
            "condition": {"id": condition.id, "name": condition.name} if condition else None,
        }
    )
