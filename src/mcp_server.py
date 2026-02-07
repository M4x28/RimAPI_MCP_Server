from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Literal

from pydantic import BaseModel, Field, conint

from mcp.server.fastmcp import FastMCP

mcp = FastMCP(name="RimWorld RIMAPI MCP")

_DEFAULT_BASE_URL: str = os.getenv("RIMAPI_BASE_URL", "http://localhost:8765").rstrip("/")


def _pydantic_validate(model_type: type[BaseModel], value: Any) -> BaseModel:
    if isinstance(value, model_type):
        return value
    if hasattr(model_type, "model_validate"):
        return model_type.model_validate(value)  # pydantic v2
    return model_type.parse_obj(value)  # pydantic v1


def _pydantic_dump(model: BaseModel) -> dict[str, Any]:
    if hasattr(model, "model_dump"):
        return model.model_dump()  # pydantic v2
    return model.dict()  # pydantic v1


class _SimpleResponse(BaseModel):
    success: bool
    errors: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    timestamp: str

    class Config:
        extra = "allow"


class _Point3(BaseModel):
    x: int
    y: int
    z: int


OrderDesignateType = Literal[
    "remove-all",
    "mine",
    "deconstruct",
    "harvest",
    "hunt",
    "Mine",
    "Deconstruct",
    "Harvest",
    "Hunt",
]


class OrderDesignateAreaRequest(BaseModel):
    map_id: int
    type: OrderDesignateType
    point_a: _Point3
    point_b: _Point3


class JobsMakeEquipRequest(BaseModel):
    map_id: int
    pawn_id: int
    item_id: int


class ColonistWorkPriorityRequest(BaseModel):
    id: int
    work: str
    priority: conint(ge=0, le=4)


def _rimapi_request(
    method: str,
    path: str,
    *,
    query: dict[str, Any] | None = None,
    json_body: Any | None = None,
    timeout_seconds: float = 30.0,
) -> dict[str, Any]:
    """Description: Perform an HTTP request to the configured RIMAPI server.
Args: method (str): Possible values: "GET" | "POST". path (str): Possible values: any /api/v1/... endpoint path. query (dict[str, Any] | None): Possible values: mapping of query parameters. json_body (Any | None): Possible values: JSON-serializable request body.
Returns: dict[str, Any]: Parsed JSON response if possible, otherwise a wrapper with ok/status/raw."""
    url = _DEFAULT_BASE_URL + path
    if query:
        clean_q = {k: v for k, v in query.items() if v is not None}
        if clean_q:
            url = url + ("?" + urllib.parse.urlencode(clean_q, doseq=True))

    data: bytes | None = None
    headers: dict[str, str] = {"Accept": "application/json"}

    if json_body is not None:
        data = json.dumps(json_body).encode("utf-8")
        headers["Content-Type"] = "application/json"

    req = urllib.request.Request(url=url, data=data, headers=headers, method=method.upper())

    try:
        with urllib.request.urlopen(req, timeout=timeout_seconds) as resp:
            status = getattr(resp, "status", 200)
            raw = resp.read().decode("utf-8", errors="replace")
            if not raw:
                return {"ok": 200 <= status < 300, "status": status, "data": {}}

            try:
                parsed = json.loads(raw)
            except Exception:
                return {"ok": 200 <= status < 300, "status": status, "raw": raw}

            if isinstance(parsed, dict):
                parsed.setdefault("_http_status", status)
                return parsed

            return {"ok": 200 <= status < 300, "status": status, "data": parsed}

    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", errors="replace") if hasattr(e, "read") else str(e)
        return {"ok": False, "status": getattr(e, "code", 0), "raw": raw}

    except urllib.error.URLError as e:
        return {"ok": False, "status": 0, "raw": str(e)}


@mcp.tool()
def post_camera_change_zoom(zoom: int | None = None) -> dict[str, object]:

    """Description: Adjusts the in-game camera's zoom level to a specified value, instantly changing the field of view. This allows for precise control over how close or far the camera is on the game map.
    Args: zoom (int | None): Possible values: any integer accepted by the API.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema:
        {
            "map_id": "<int>",
            "from": {
                "x": "<int>",
                "y": "<int>",
                "z": "<int>"
            },
            "to": {
                "x": "<int>",
                "y": "<int>",
                "z": "<int>"
            }
        }
    Response schema:
        {
            "success": "<bool>",
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('POST', "/api/v1/camera/change/zoom", query={"zoom": zoom}, json_body=None)

@mcp.tool()
def post_camera_change_position(x: int | None = None, y: int | None = None) -> dict[str, object]:

    """Description: Instantly moves the in-game camera to the specified world coordinates on the current map.
    Args: x (int | None): Possible values: any integer accepted by the API. y (int | None): Possible values: any integer accepted by the API.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema:
        {
            "from": {
                "x": "<int>",
                "z": "<int>"
            },
            "to": {
                "x": "<int>",
                "z": "<int>"
            }
        }
    Response schema:
        {
            "success": "<bool>",
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('POST', "/api/v1/camera/change/position", query={"x": x, "y": y}, json_body=None)

@mcp.tool()
def post_stream_start() -> dict[str, object]:

    """Description: Starts a live video stream of the game's current camera view. This endpoint initiates a real-time broadcast of the rendered gameplay, capturing exactly what is visible in the player's main viewport.
    Args: None.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema:
        {
            "from": {
                "x": "<int>",
                "z": "<int>"
            },
            "to": {
                "x": "<int>",
                "z": "<int>"
            }
        }
    Response schema:
        {
            "success": "<bool>",
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('POST', "/api/v1/stream/start", query=None, json_body=None)

@mcp.tool()
def post_stream_stop() -> dict[str, object]:

    """Description: Gracefully stops the active live video stream of the game's camera view.
    Args: None.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema:
        {
            "from": {
                "x": "<int>",
                "z": "<int>"
            },
            "to": {
                "x": "<int>",
                "z": "<int>"
            }
        }
    Response schema:
        {
            "success": "<bool>",
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('POST', "/api/v1/stream/stop", query=None, json_body=None)

@mcp.tool()
def post_stream_setup(payload: dict[str, object], ip: str | None = None, port: int | None = None, frame_width: int | None = None, frame_height: int | None = None, fps: int | None = None, quality: int | None = None) -> dict[str, object]:

    """Description: Configures the parameters and settings for the live video stream of the game's camera view before starting it.
    Args: ip (str | None): Possible values: any string accepted by the API. port (int | None): Possible values: any integer accepted by the API. frame_width (int | None): Possible values: any integer accepted by the API. frame_height (int | None): Possible values: any integer accepted by the API. fps (int | None): Possible values: any integer accepted by the API. quality (int | None): Possible values: any integer accepted by the API. payload (dict[str, object]): Possible values: JSON object matching the API schema.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema:
        {
            "port": "<int>",
            "address": "<string>",
            "frame_width": "<int>",
            "frame_height": "<int>",
            "target_fps": "<int>",
            "jpeg_quality": "<int>"
        }
    Response schema:
        {
            "success": "<bool>",
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('POST', "/api/v1/stream/setup", query={"ip": ip, "port": port, "frame_width": frame_width, "frame_height": frame_height, "fps": fps, "quality": quality}, json_body=payload)

@mcp.resource('rimworld:///api/v1/stream/status')
def get_stream_status() -> dict[str, object]:

    """Description: Gracefully stops the active live video stream of the game's camera view.
    Args: None.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": {
                "is_streaming": "<bool>",
                "config": {
                    "port": "<int>",
                    "address": "<string>",
                    "frame_width": "<int>",
                    "frame_height": "<int>",
                    "target_fps": "<int>",
                    "jpeg_quality": "<int>"
                }
            },
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v1/stream/status", query=None, json_body=None)

@mcp.resource('rimworld:///api/v1/core/docs/export')
def get_core_docs_export() -> dict[str, object]:

    """Description: Generates and exports comprehensive documentation for all available API endpoints. Returning documentation in requested format both in response and as file in mod_path/docs/ directory.
    Args: None.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema: None."""

    return _rimapi_request('GET', "/api/v1/core/docs/export", query=None, json_body=None)

@mcp.resource('rimworld:///api/v1/docs')
def get_docs() -> dict[str, object]:

    """Description: Get documentation for all available API endpoints in requested format.
    Args: None.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema: None."""

    return _rimapi_request('GET', "/api/v1/docs", query=None, json_body=None)

@mcp.resource('rimworld:///api/v1/docs/extensions/{extensionId}')
def get_docs_extensions_extensionid(extensionId: int) -> dict[str, object]:

    """Description: Get documentation for all available API endpoints in requested format.
    Args: extensionId (int): Possible values: any integer accepted by the API.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema: None."""

    return _rimapi_request('GET', f"/api/v1/docs/extensions/{extensionId}", query=None, json_body=None)

@mcp.resource('rimworld:///api/v1/docs/health')
def get_docs_health() -> dict[str, object]:

    """Description: Get documentation for all available API endpoints in requested format.
    Args: None.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema: None."""

    return _rimapi_request('GET', "/api/v1/docs/health", query=None, json_body=None)

@mcp.resource('rimworld:///api/v1/docs/export')
def get_docs_export() -> dict[str, object]:

    """Description: Get documentation for all available API endpoints in requested format.
    Args: None.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema: None."""

    return _rimapi_request('GET', "/api/v1/docs/export", query=None, json_body=None)

@mcp.tool()
def post_builder_copy(payload: dict[str, object]) -> dict[str, object]:

    """Description: Copies a specified area of the map, including buildings, items, and terrain. The copied data can be used with the paste endpoint.
    Args: payload (dict[str, object]): Possible values: JSON object matching the API schema.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema:
        {
            "from": {
                "x": "<int>",
                "z": "<int>"
            },
            "to": {
                "x": "<int>",
                "z": "<int>"
            }
        }
    Response schema:
        {
            "map_id": "<int>",
            "point_a": {
                "x": "<int>",
                "y": "<int>",
                "z": "<int>"
            },
            "point_b": {
                "x": "<int>",
                "y": "<int>",
                "z": "<int>"
            }
        }"""

    return _rimapi_request('POST', "/api/v1/builder/copy", query=None, json_body=payload)

@mcp.tool()
def post_builder_paste(payload: dict[str, object]) -> dict[str, object]:

    """Description: Pastes a previously copied area to a new location on the map.
    Args: payload (dict[str, object]): Possible values: JSON object matching the API schema.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema:
        {
            "map_id": "<int>",
            "position": {
                "x": "<int>",
                "y": "<int>",
                "z": "<int>"
            },
            "blueprint": {
                "width": "<int>",
                "height": "<int>",
                "floors": [
                    {
                        "def_name": "<string>",
                        "rel_x": "<int>",
                        "rel_z": "<int>"
                    },
                    {
                        "def_name": "<string>",
                        "rel_x": "<int>",
                        "rel_z": "<int>"
                    }
                ],
                "buildings": [
                    {
                        "def_name": "<string>",
                        "stuff_def_name": "<string>",
                        "rel_x": "<int>",
                        "rel_z": "<int>",
                        "rotation": "<int>"
                    },
                    {
                        "def_name": "<string>",
                        "stuff_def_name": "<string>",
                        "rel_x": "<int>",
                        "rel_z": "<int>",
                        "rotation": "<int>"
                    },
                    {
                        "def_name": "<string>",
                        "stuff_def_name": "<string>",
                        "rel_x": "<int>",
                        "rel_z": "<int>",
                        "rotation": "<int>"
                    }
                ]
            },
            "clear_obstacles": "<bool>"
        }
    Response schema:
        {
            "success": "<bool>",
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('POST', "/api/v1/builder/paste", query=None, json_body=payload)

@mcp.tool()
def post_builder_blueprint(payload: dict[str, object]) -> dict[str, object]:

    """Description: Places blueprints for a copied area, allowing colonists to construct the buildings.
    Args: payload (dict[str, object]): Possible values: JSON object matching the API schema.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema:
        {
            "map_id": "<int>",
            "position": {
                "x": "<int>",
                "y": "<int>",
                "z": "<int>"
            },
            "blueprint": {
                "width": "<int>",
                "height": "<int>",
                "floors": [
                    {
                        "def_name": "<string>",
                        "rel_x": "<int>",
                        "rel_z": "<int>"
                    },
                    {
                        "def_name": "<string>",
                        "rel_x": "<int>",
                        "rel_z": "<int>"
                    }
                ],
                "buildings": [
                    {
                        "def_name": "<string>",
                        "stuff_def_name": "<string>",
                        "rel_x": "<int>",
                        "rel_z": "<int>",
                        "rotation": "<int>"
                    },
                    {
                        "def_name": "<string>",
                        "stuff_def_name": "<string>",
                        "rel_x": "<int>",
                        "rel_z": "<int>",
                        "rotation": "<int>"
                    },
                    {
                        "def_name": "<string>",
                        "stuff_def_name": "<string>",
                        "rel_x": "<int>",
                        "rel_z": "<int>",
                        "rotation": "<int>"
                    }
                ]
            }
        }
    Response schema:
        {
            "success": "<bool>",
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('POST', "/api/v1/builder/blueprint", query=None, json_body=payload)

@mcp.tool()
def post_dev_console(payload: dict[str, object]) -> dict[str, object]:

    """Description: A development and debugging endpoint that allows interaction with the game's internal logging system. This provides programmatic control over the developer console, allowing sending log messages, clearing console.
    Args: payload (dict[str, object]): Possible values: JSON object matching the API schema.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema:
        {
            "action": "<string>",
            "message": "<string>"
        }
    Response schema:
        {
            "success": "<bool>",
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('POST', "/api/v1/dev/console", query=None, json_body=payload)

@mcp.resource('rimworld:///api/v1/dev/materials-atlas')
def get_dev_materials_atlas() -> dict[str, object]:

    """Description: Retrieves the development-level materials atlas data, which contains the internal mapping of material definitions to their graphical textures, shaders, and rendering properties.
    Args: None.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": {
                "materials": [
                    "<string>",
                    "<string>",
                    "<string>",
                    "<string>",
                    "<string>",
                    "<string>",
                    "<string>",
                    "<string>",
                    "<string>",
                    "<string>",
                    "<string>",
                    "<string>",
                    "<string>",
                    "<string>",
                    "<string>",
                    "<string>",
                    "<string>",
                    "<string>",
                    "<string>",
                    "<string>",
                    "<string>",
                    "<string>",
                    "<string>",
                    "<string>",
                    "<string>"
                ]
            },
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v1/dev/materials-atlas", query=None, json_body=None)

@mcp.tool()
def post_dev_materials_atlas_clear() -> dict[str, object]:

    """Description: Clears the in‑memory materials atlas cache, forcing the game to reload material textures, shaders, and rendering properties from disk on‑demand.
    Args: None.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('POST', "/api/v1/dev/materials-atlas/clear", query=None, json_body=None)

@mcp.tool()
def post_dev_stuff_color(payload: dict[str, object]) -> dict[str, object]:

    """Description: A development tool endpoint that modifies the visual color properties of a specific "stuff" material in-game. "Stuff" in RimWorld refers to the base materials that items and structures are made from (e.g., wood, steel, cloth, plasteel). This endpoint allows for real-time adjustment of a material's displayed color, primarily used for visual customization, debugging, or mod development testing.
    Args: payload (dict[str, object]): Possible values: JSON object matching the API schema.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema:
        {
            "name": "<string>",
            "hex": "<string>"
        }
    Response schema:
        {
            "success": "<bool>",
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('POST', "/api/v1/dev/stuff/color", query=None, json_body=payload)

@mcp.resource('rimworld:///api/v1/factions')
def get_factions() -> dict[str, object]:

    """Description: Retrieves a list of all factions currently known in the game world.
    Args: None.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": [
                {
                    "load_id": "<int>",
                    "def_name": "<string>",
                    "name": "<string>",
                    "is_player": "<bool>",
                    "relation": "<string>",
                    "goodwill": "<int>"
                },
                {
                    "load_id": "<int>",
                    "def_name": "<string>",
                    "name": "<string>",
                    "is_player": "<bool>",
                    "relation": "<string>",
                    "goodwill": "<int>"
                },
                {
                    "load_id": "<int>",
                    "def_name": "<string>",
                    "name": "<string>",
                    "is_player": "<bool>",
                    "relation": "<string>",
                    "goodwill": "<int>"
                },
                {
                    "load_id": "<int>",
                    "def_name": "<string>",
                    "name": "<string>",
                    "is_player": "<bool>",
                    "relation": "<string>",
                    "goodwill": "<int>"
                }
            ],
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v1/factions", query=None, json_body=None)

@mcp.resource('rimworld:///api/v1/faction/player')
def get_faction_player() -> dict[str, object]:

    """Description: Returns detailed information about the player's own faction.
    Args: None.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": {
                "load_id": "<int>",
                "def_name": "<string>",
                "name": "<string>",
                "is_player": "<bool>",
                "leader_title": "<string>",
                "leader_id": "<int>"
            },
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v1/faction/player", query=None, json_body=None)

@mcp.resource('rimworld:///api/v1/faction?id={id}')
def get_faction(id: int | None = None) -> dict[str, object]:

    """Description: Retrieves detailed information about a specific faction identified by id.
    Args: id (int | None): Possible values: any integer accepted by the API.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": {
                "load_id": "<int>",
                "def_name": "<string>",
                "name": "<string>",
                "is_player": "<bool>",
                "leader_title": "<string>",
                "leader_id": "<int>"
            },
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v1/faction", query={"id": id}, json_body=None)

@mcp.resource('rimworld:///api/v1/faction/relation-with?id={id}&other_id={other_id}')
def get_faction_relation_with(id: int | None = None, other_id: int | None = None) -> dict[str, object]:

    """Description: Gets the diplomatic relationship status between two specified factions.
    Args: id (int | None): Possible values: any integer accepted by the API. other_id (int | None): Possible values: any integer accepted by the API.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": {
                "goodwill": "<int>",
                "relation_kind": "<string>"
            },
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v1/faction/relation-with", query={"id": id, "other_id": other_id}, json_body=None)

@mcp.resource('rimworld:///api/v1/faction/relations')
def get_faction_relations() -> dict[str, object]:

    """Description: Retrieves the diplomatic relationship status between selected by id faction and all other factions. ``` curl --request GET \ --url http://localhost:8765/api/v1/faction/relations?id=2 ``` ``` { "label": "lowercase label", "message": "uppercase message", "letter_def": "NeutralEvent" } ``` ``` { "success": true, "errors": [], "warnings": [], "timestamp": "2025-12-08T19:13:29.997162Z" } ```
    Args: None.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema: None."""

    return _rimapi_request('GET', "/api/v1/faction/relations", query=None, json_body=None)

@mcp.resource('rimworld:///api/v1/faction/def?name={name}')
def get_faction_def(name: str | None = None) -> dict[str, object]:

    """Description: Fetches the raw definition data (Def) for a faction.
    Args: name (str | None): Possible values: any string accepted by the API.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": {
                "def_name": "<string>",
                "pawn_singular": "<string>",
                "pawns_plural": "<string>",
                "leader_title": "<string>",
                "category_tag": "<string>",
                "hostile_to_factionless_humanlikes": "<bool>",
                "starting_count_at_world_creation": "<string>",
                "permanent_enemy": "<bool>",
                "natural_enemy": "<bool>",
                "classic_ideo": "<bool>",
                "hidden_ideo": "<bool>",
                "can_siege": "<bool>",
                "can_stage_attacks": "<bool>",
                "can_use_avoid_grid": "<bool>",
                "can_psychic_ritual_siege": "<bool>",
                "earliest_raid_days": "<float>"
            },
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v1/faction/def", query={"name": name}, json_body=None)

@mcp.tool()
def post_faction_change_goodwill(payload: dict[str, object]) -> dict[str, object]:

    """Description: Manually **change** the goodwill value between two factions by a specified amount.
    Args: payload (dict[str, object]): Possible values: JSON object matching the API schema.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema:
        {
            "id": "<int>",
            "other_id": "<int>",
            "value": "<int>",
            "send_message": "<bool>",
            "can_send_hostility_letter": "<bool>"
        }
    Response schema:
        {
            "success": "<bool>",
            "data": {
                "goodwill": "<int>",
                "relation_kind": "<string>"
            },
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('POST', "/api/v1/faction/change/goodwill", query=None, json_body=payload)

@mcp.tool()
def post_faction_goodwill(payload: dict[str, object]) -> dict[str, object]:

    """Description: Sets the goodwill value between two factions.
    Args: payload (dict[str, object]): Possible values: JSON object matching the API schema.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema:
        {
            "id": "<int>",
            "other_id": "<int>",
            "value": "<int>"
        }
    Response schema:
        {
            "success": "<bool>",
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('POST', "/api/v1/faction/goodwill", query=None, json_body=payload)

@mcp.resource('rimworld:///api/v1/faction/icon?id={id}')
def get_faction_icon(id: int | None = None) -> dict[str, object]:

    """Description: Retrieves the visual icon and primary color associated with a specific faction. The image is returned as a **Base64 encoded string** (PNG format), suitable for direct embedding in web frontends.
    Args: id (int | None): Possible values: any integer accepted by the API.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": {
                "image": {
                    "result": "<string>",
                    "image_base_64": "<string>"
                },
                "color": "<string>"
            },
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v1/faction/icon", query={"id": id}, json_body=None)

@mcp.resource('rimworld:///api/v1/version')
def get_version() -> dict[str, object]:

    """Description: Retrieves version information for the game, the REST API mod, and the API itself. This endpoint provides essential identification metadata that can be used for compatibility checks, debugging, and system documentation.
    Args: None.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": {
                "rim_world_version": "<string>",
                "mod_version": "<string>",
                "api_version": "<string>"
            },
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v1/version", query=None, json_body=None)

@mcp.resource('rimworld:///api/v1/game/state')
def get_game_state() -> dict[str, object]:

    """Description: Disable server caching for endpoint results.
    Args: None.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": {
                "game_tick": "<int>",
                "colony_wealth": "<float>",
                "colonist_count": "<int>",
                "storyteller": "<string>",
                "is_paused": "<bool>"
            },
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v1/game/state", query=None, json_body=None)

@mcp.resource('rimworld:///api/v1/mods/info')
def get_mods_info() -> dict[str, object]:

    """Description: Manually triggers a complete flush of the API's internal caching system.
    Args: None.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": [
                {
                    "name": "<string>",
                    "package_id": "<string>",
                    "load_order": "<int>"
                },
                {
                    "name": "<string>",
                    "package_id": "<string>",
                    "load_order": "<int>"
                },
                {
                    "name": "<string>",
                    "package_id": "<string>",
                    "load_order": "<int>"
                },
                {
                    "name": "<string>",
                    "package_id": "<string>",
                    "load_order": "<int>"
                },
                {
                    "name": "<string>",
                    "package_id": "<string>",
                    "load_order": "<int>"
                },
                {
                    "name": "<string>",
                    "package_id": "<string>",
                    "load_order": "<int>"
                }
            ],
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v1/mods/info", query=None, json_body=None)

@mcp.tool()
def post_game_select_area() -> dict[str, object]:

    """Description: Simulates a drag-select action in the game world (UI). Selects all selectable objects (colonists, items, etc.) within the rectangle defined by PositionA and PositionB.
    Args: None.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('POST', "/api/v1/game/select-area", query=None, json_body=None)

@mcp.tool()
def post_select(type: str | None = None, id: int | None = None) -> dict[str, object]:

    """Description: Selects a specific in-game object (pawn, building, item, etc.) based on its type and unique identifier.
    Args: type (str | None): Possible values: any string accepted by the API. id (int | None): Possible values: any integer accepted by the API.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('POST', "/api/v1/select", query={"type": type, "id": id}, json_body=None)

@mcp.tool()
def post_deselect() -> dict[str, object]:

    """Description: Clears the current in-game selection, removing any highlighted objects and returning the interface to a neutral state.
    Args: None.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('POST', "/api/v1/deselect", query=None, json_body=None)

@mcp.tool()
def post_open_pawn_tab(name: str | None = None) -> dict[str, object]:

    """Description: Opens a specific information panel (tab) for the currently SELECTED pawn in the game's inspection pane. This endpoint allows external control to view detailed information about a pawn's health, equipment, needs, relationships, and other attributes—mirroring the tab interface. Must be used after selecting a pawn with the /api/v1/select endpoint.
    Args: name (str | None): Possible values: log, gear, social, bio, needs, health.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('POST', "/api/v1/open-tab", query={"name": name}, json_body=None)

@mcp.resource('rimworld:///api/v1/datetime')
def get_datetime() -> dict[str, object]:

    """Description: Retrieves the current in-game date and time according to the RimWorld world calendar.
    Args: None.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": {
                "datetime": "<string>"
            },
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v1/datetime", query=None, json_body=None)

@mcp.resource('rimworld:///api/v1/datetime/tile')
def get_datetime_tile() -> dict[str, object]:

    """Description: Retrieves the current in-game date and time according to the RimWorld world calendar.
    Args: None.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": {
                "datetime": "<string>"
            },
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v1/datetime/tile", query=None, json_body=None)

@mcp.resource('rimworld:///api/v1/def/all')
def get_def_all() -> dict[str, object]:

    """Description: USE WITH CAUTION VERY LONG ANSWERs. Retrieves comprehensive information about all game definition entries (defs) from RimWorld's data system. Definitions are the core data structures that define nearly every element in the game, including items, buildings, creatures, terrain, research projects, and more. Info - Things Defs Example ``` { "def_name": "Beer", "label": "beer", "description": "The first beverage besides water ever consumed by mankind. Beer can taste good, but its main effect is intoxication. Excessive consumption can lead to alcohol blackouts and, over time, addiction.", "category": "Item", "thing_class": "ThingWithComps", "stat_base": { "max_hit_points": 50.0, "flammability": 0.5, "deterioration_rate": 0.5, "beauty": -4.0, "market_value": 12.0, "mass": 0.3, "nutrition": 0.08 }, "is_weapon": true, "is_apparel": false, "is_item": true, "is_pawn": false, "is_plant": false, "is_building": false, "is_medicine": false, "is_drug": true, "market_value": 12.0, "mass": 0.3, "max_hit_points": 50.0, "flammability": 0.5, "stack_limit": 25, "nutrition": 0.08, "work_to_make": 1.0, "work_to_build": 1.0, "beauty": -4.0, "max_health": 0.0, "armor_rating__sharp": 0.0, "armor_rating__blunt": 0.0, "armor_rating__heat": 0.0, "insulation__cold": 0.0, "insulation__heat": 0.0 } ``` - Incidents Defs Example ``` { "def_name": "BloodRain", "label": "Blood rain", "base_chance": 0.5, "base_chance_with_royalty": -1.0, "letter_def_name": "ThreatBig", "population_effect": "0", "min_population": 0, "min_threat_points": -3.40282347E+38, "max_threat_points": 3.40282347E+38, "category": "ThreatBig", "should_ignore_recent_weighting": false, "tags": [], "disallowed_biomes": [], "allowed_biomes": [], "require_colonists_present": false }, ``` - Conditions Defs - PawnKind Defs - Trait Defs - Research Defs - Hediff Defs Example ``` { "def_name": "GoJuiceHigh", "label": "High on go-juice", "description": "Go-juice in the bloodstream. It supercharges combat-related abilities, and instantly increases psyfocus when first injected.", "hediff_class": "Hediff_High", "is_addiction": false, "makes_sick_thought": false, "severity_per_day": 0.0, "max_severity": 1.0, "tendable": false, "is_bad": false, "stages": [ { "min_severity": 0.0, "death_mtb_days": -1.0, "pain_factor": 0.1, "forget_memory_thought_mtb_days": -1.0, "vomit_mtb_days": -1.0, "mental_break_mtb_days": -1.0 } ] } ``` - Skill Defs - WorkType Defs - Need Defs - Thought Defs - Stat Defs - WorldObject Defs - Biome Defs - Terrain Defs - Recipe Defs - Body Defs - BodyPart Defs - Faction Defs - Sound Defs - DesignationCategory Defs - JoyKind Defs - Meme Defs - Precept Defs - Ability Defs - Gene Defs - Weather Defs - RoomRole Defs - RoomStat Defs - MentalState Defs - DrugPolicy Defs - Plant Defs - Animal Defs - Storyteller Defs Example ``` { "def_name": "Cassandra" }, { "def_name": "Phoebe" }, { "def_name": "Randy" }, { "def_name": "Tutor" } ``` - Difficulty Defs Example ``` { "def_name": "Peaceful" }, { "def_name": "Easy" }, { "def_name": "Medium" }, { "def_name": "Rough" }, { "def_name": "Hard" }, { "def_name": "Extreme" }, { "def_name": "Custom" } ```
    Args: None.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": {
                "things_defs": [
                    {
                        "def_name": "<string>",
                        "label": "<string>",
                        "description": "<string>",
                        "category": "<string>",
                        "thing_class": "<string>",
                        "stat_base": {
                            "max_hit_points": "<float>",
                            "deterioration_rate": "<float>",
                            "mass": "<float>",
                            "flammability": "<float>",
                            "beauty": "<float>",
                            "market_value": "<float>"
                        },
                        "is_weapon": "<bool>",
                        "is_apparel": "<bool>",
                        "is_item": "<bool>",
                        "is_pawn": "<bool>",
                        "is_plant": "<bool>",
                        "is_building": "<bool>",
                        "is_medicine": "<bool>",
                        "is_drug": "<bool>",
                        "market_value": "<float>",
                        "mass": "<float>",
                        "max_hit_points": "<float>",
                        "flammability": "<float>",
                        "stack_limit": "<int>",
                        "nutrition": "<float>",
                        "work_to_make": "<float>",
                        "work_to_build": "<float>",
                        "beauty": "<float>",
                        "max_health": "<float>",
                        "armor_rating__sharp": "<float>",
                        "armor_rating__blunt": "<float>",
                        "armor_rating__heat": "<float>",
                        "insulation__cold": "<float>",
                        "insulation__heat": "<float>"
                    },
                    "<null>"
                ],
                "incidents_defs": [
                    "<any>"
                ],
                "conditions_defs": [
                    "<any>"
                ],
                "pawn_kind_defs": [
                    "<any>"
                ],
                "trait_defs": [
                    "<any>"
                ],
                "research_defs": [
                    "<any>"
                ],
                "hediff_defs": [
                    "<any>"
                ],
                "skill_defs": [
                    "<any>"
                ],
                "work_type_defs": [
                    "<any>"
                ],
                "need_defs": [
                    "<any>"
                ],
                "stat_defs": [
                    "<any>"
                ],
                "world_object_defs": [
                    "<any>"
                ],
                "biome_defs": [
                    "<any>"
                ],
                "terrain_defs": [
                    "<any>"
                ],
                "recipe_defs": [
                    "<any>"
                ],
                "body_defs": [
                    "<any>"
                ],
                "body_part_defs": [
                    "<any>"
                ],
                "faction_defs": [
                    "<any>"
                ],
                "sound_defs": [
                    "<any>"
                ],
                "designation_category_defs": [
                    "<any>"
                ],
                "joy_kind_defs": [
                    "<any>"
                ],
                "meme_defs": [
                    "<any>"
                ],
                "precept_defs": [
                    "<any>"
                ],
                "ability_defs": [
                    "<any>"
                ],
                "gene_defs": [
                    "<any>"
                ],
                "weather_defs": [
                    "<any>"
                ],
                "room_role_defs": [
                    "<any>"
                ],
                "room_stat_defs": [
                    "<any>"
                ],
                "mental_state_defs": [
                    "<any>"
                ],
                "drug_policy_defs": [
                    "<any>"
                ],
                "plant_defs": [
                    "<any>"
                ],
                "animal_defs": [
                    "<any>"
                ]
            },
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v1/def/all", query=None, json_body=None)

@mcp.tool()
def post_game_send_letter(payload: dict[str, object]) -> dict[str, object]:

    """Description: Manually triggers an in-game notification letter (message) with custom title, text, and type (e.g., neutral, negative, positive, threat).
    Args: payload (dict[str, object]): Possible values: JSON object matching the API schema.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema:
        {
            "label": "<string>",
            "message": "<string>",
            "letter_def": "<string>"
        }
    Response schema:
        {
            "success": "<bool>",
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('POST', "/api/v1/game/send/letter", query=None, json_body=payload)

@mcp.tool()
def post_game_speed(speed: int | None = None) -> dict[str, object]:

    """Description: Sets the current game time speed. Info **Speed Values:** ``` `0`: Paused `1`: Normal Speed `2`: Fast Speed `3`: Super Fast Speed `4`: Ultra Fast (Dev Mode only) ```
    Args: speed (int | None): Possible values: any integer accepted by the API.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('POST', "/api/v1/game/speed", query={"speed": speed}, json_body=None)

@mcp.tool()
def post_game_save(name: str | None = None) -> dict[str, object]:

    """Description: Saves the current game state to a file with the specified name.
    Args: name (str | None): Possible values: any string accepted by the API.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('POST', "/api/v1/game/save", query={"name": name}, json_body=None)

@mcp.tool()
def post_game_load(name: str | None = None) -> dict[str, object]:

    """Description: Try to loads a game state from a save file with the specified name.
    Args: name (str | None): Possible values: any string accepted by the API.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('POST', "/api/v1/game/load", query={"name": name}, json_body=None)

@mcp.tool()
def post_game_start_devquick() -> dict[str, object]:

    """Description: Starts a new game immediately using the developer 'quick start' configuration, bypassing character selection and landing site choice. This is useful for rapid testing.
    Args: None.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('POST', "/api/v1/game/start/devquick", query=None, json_body=None)

@mcp.tool()
def post_game_start(payload: dict[str, object]) -> dict[str, object]:

    """Description: This endpoint starts a new RimWorld game with the specified configuration parameters. It initializes a new game world with the given storyteller, difficulty, map settings, and planet generation parameters. Getting Available Options Storyteller names, difficulty levels, and other definition values can be retrieved from the `/api/v1/def/all` endpoint. This endpoint provides comprehensive information about all game definitions, including: - **Storyteller definitions** - **Difficulty settings** **Example usage:** ``` curl --request GET \ --url http://localhost:8765/api/v1/def/all ``` The response is a large json structure from the game, it contains categorized definitions that can be used to populate the parameters for this game start request.
    Args: payload (dict[str, object]): Possible values: JSON object matching the API schema.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema:
        {
            "storyteller_name": "<string>",
            "difficulty_name": "<string>",
            "map_size": "<int>",
            "permadeath": "<bool>",
            "planet_coverage": "<float>",
            "world_seed": "<string>",
            "starting_tile": "<string>",
            "starting_season": "<string>",
            "overall_rainfall": "<int>",
            "overall_temperature": "<int>",
            "overall_population": "<int>",
            "landmark_density": "<int>"
        }
    Response schema:
        {
            "success": "<bool>",
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('POST', "/api/v1/game/start", query=None, json_body=payload)

@mcp.resource('rimworld:///api/v1/game/settings')
def get_game_settings() -> dict[str, object]:

    """Description: Retrieves the current game configuration settings. This endpoint provides access to various gameplay, audio, video, and interface preferences.
    Args: None.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": {
                "language": "<string>",
                "run_in_background": "<bool>",
                "development_mode": "<bool>",
                "log_verbose": "<bool>",
                "temperature_mode": "<string>",
                "autosave_interval": "<bool>",
                "resolution": "<string>",
                "fullscreen": "<bool>",
                "user_interface_scale": "<float>",
                "custom_cursor_enabled": "<bool>",
                "hats_only_on_map": "<bool>",
                "plant_wind_sway": "<bool>",
                "max_number_of_player_settlements": "<int>",
                "volume_master": "<float>",
                "volume_game": "<float>",
                "volume_music": "<float>",
                "volume_ambient": "<float>",
                "pause_on_load": "<bool>",
                "pause_on_urgent_letter": "<string>",
                "automatic_pause_on_letter": "<bool>",
                "edge_screen_scroll": "<bool>",
                "map_drag_sensitivity": "<float>",
                "zoom_to_mouse": "<bool>",
                "show_realtime_clock": "<bool>",
                "resource_readout_categorized": "<bool>",
                "show_animal_names": "<bool>",
                "reset_mods_config_on_crash": "<bool>",
                "texture_compression": "<int>"
            },
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v1/game/settings", query=None, json_body=None)

@mcp.tool()
def post_game_settings_toggle_run_in_background() -> dict[str, object]:

    """Description: Toggles or sets the "Run in Background" setting. The request body determines the desired state.
    Args: None.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": "<bool>",
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('POST', "/api/v1/game/settings/toggle/run-in-background", query=None, json_body=None)

@mcp.resource('rimworld:///api/v1/game/settings/run-in-background')
def get_game_settings_run_in_background() -> dict[str, object]:

    """Description: Retrieves the current state of the "Run in Background" setting.
    Args: None.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": "<bool>",
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v1/game/settings/run-in-background", query=None, json_body=None)

@mcp.resource('rimworld:///api/v1/quests?map_id={map_id}')
def get_quests(map_id: int | None = None) -> dict[str, object]:

    """Description: Retrieves a list of all active and historical quests.
    Args: map_id (int | None): Possible values: any integer accepted by the API.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": {
                "active_quests": [
                    {
                        "id": "<int>",
                        "quest_def": "<string>",
                        "name": "<string>",
                        "description": "<string>",
                        "state": "<string>",
                        "expiry_hours": "<float>",
                        "reward": [
                            "<string>"
                        ]
                    }
                ],
                "historical_quests": [
                    {
                        "id": "<int>",
                        "quest_def": "<string>",
                        "name": "<string>",
                        "description": "<string>",
                        "state": "<string>",
                        "expiry_hours": "<float>",
                        "reward": [
                            "<any>"
                        ]
                    }
                ]
            },
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v1/quests", query={"map_id": map_id}, json_body=None)

@mcp.resource('rimworld:///api/v1/incidents?map_id={map_id}')
def get_incidents(map_id: int | None = None) -> dict[str, object]:

    """Description: Description
    Args: map_id (int | None): Possible values: any integer accepted by the API.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": {
                "incidents": [
                    {
                        "incident_def": "<string>",
                        "label": "<string>",
                        "category": "<string>",
                        "incident_hour": "<float>",
                        "days_since_occurred": "<float>"
                    },
                    {
                        "incident_def": "<string>",
                        "label": "<string>",
                        "category": "<string>",
                        "incident_hour": "<float>",
                        "days_since_occurred": "<float>"
                    }
                ]
            },
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v1/incidents", query={"map_id": map_id}, json_body=None)

@mcp.resource('rimworld:///api/v1/lords?map_id={map_id}')
def get_lords(map_id: int | None = None) -> dict[str, object]:

    """Description: Retrieves detailed information about all active "Lord" processes on a specified map. In RimWorld, a Lord represents a high-level AI manager that coordinates groups of pawns toward a common objective—such as raiding, visiting or trading.
    Args: map_id (int | None): Possible values: any integer accepted by the API.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": [
                {
                    "load_id": "<int>",
                    "faction_name": "<string>",
                    "faction_def_name": "<string>",
                    "lord_job_type": "<string>",
                    "current_toil_name": "<string>",
                    "ticks_in_toil": "<int>",
                    "num_pawns_lost_violently": "<int>",
                    "num_pawns_ever_gained": "<int>",
                    "owned_pawn_ids": [
                        "<string>"
                    ],
                    "owned_building_ids": [
                        "<any>"
                    ],
                    "any_active_pawn": "<bool>"
                },
                {
                    "load_id": "<int>",
                    "faction_name": "<string>",
                    "faction_def_name": "<string>",
                    "lord_job_type": "<string>",
                    "current_toil_name": "<string>",
                    "ticks_in_toil": "<int>",
                    "num_pawns_lost_violently": "<int>",
                    "num_pawns_ever_gained": "<int>",
                    "owned_pawn_ids": [
                        "<string>"
                    ],
                    "owned_building_ids": [
                        "<any>"
                    ],
                    "any_active_pawn": "<bool>"
                }
            ],
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v1/lords", query={"map_id": map_id}, json_body=None)

@mcp.tool()
def post_incident_trigger(payload: dict[str, object]) -> dict[str, object]:

    """Description: Manually triggers a specific in-game incident (event) immediately.
    Args: payload (dict[str, object]): Possible values: JSON object matching the API schema.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema:
        {
            "name": "<string>",
            "map_id": "<string>",
            "incident_parms": {
                "points": "<float>",
                "forced": "<bool>",
                "faction": "<string>",
                "send_letter": "<bool>",
                "custom_letter_label": "<string>",
                "custom_letter_text": "<string>"
            }
        }
    Response schema:
        {
            "success": "<bool>",
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('POST', "/api/v1/incident/trigger", query=None, json_body=payload)

@mcp.resource('rimworld:///api/v1/incidents/top?limit={limit}')
def get_incidents_top(limit: int | None = None) -> dict[str, object]:

    """Description: Returns a list of incidents with the highest current weight (probability) of occurring, based on the current Storyteller settings and game state. Accepts an optional `limit` parameter.
    Args: limit (int | None): Possible values: any integer accepted by the API.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": [
                {
                    "def_name": "<string>",
                    "label": "<string>",
                    "category": "<string>",
                    "current_weight": "<float>"
                },
                {
                    "def_name": "<string>",
                    "label": "<string>",
                    "category": "<string>",
                    "current_weight": "<float>"
                },
                {
                    "def_name": "<string>",
                    "label": "<string>",
                    "category": "<string>",
                    "current_weight": "<float>"
                }
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v1/incidents/top", query={"limit": limit}, json_body=None)

@mcp.resource('rimworld:///api/v1/incident/chance?incident_def_name={incident_def_name}')
def get_incident_chance(incident_def_name: str | None = None) -> dict[str, object]:

    """Description: Calculates the specific probability weight for a single incident definition.
    Args: incident_def_name (str | None): Possible values: any string accepted by the API.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": {
                "value": "<float>"
            },
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v1/incident/chance", query={"incident_def_name": incident_def_name}, json_body=None)

@mcp.resource('rimworld:///api/v1/world/caravans')
def get_world_caravans() -> dict[str, object]:

    """Description: Retrieves a list of all active caravans currently on the world map. This includes the player's caravans and visible non-player caravans. Returns details about location, destination, and contents (pawns/items).
    Args: None.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": [
                {
                    "id": "<int>",
                    "name": "<string>",
                    "is_player_controlled": "<bool>",
                    "position": {
                        "x": "<int>",
                        "y": "<int>",
                        "z": "<int>"
                    },
                    "tile": "<int>",
                    "pawns": [
                        {
                            "id": "<int>",
                            "name": "<string>"
                        }
                    ],
                    "items": [
                        {
                            "thing_id": "<int>",
                            "def_name": "<string>",
                            "label": "<string>",
                            "categories": [
                                "<any>"
                            ],
                            "position": {
                                "x": "<int>",
                                "y": "<int>",
                                "z": "<int>"
                            },
                            "stack_count": "<int>",
                            "market_value": "<float>",
                            "is_forbidden": "<bool>",
                            "quality": "<int>",
                            "hit_points": "<int>",
                            "max_hit_points": "<int>"
                        }
                    ],
                    "mass_usage": "<float>",
                    "mass_capacity": "<float>",
                    "forageability": "<string>",
                    "visibility": "<string>"
                }
            ],
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v1/world/caravans", query=None, json_body=None)

@mcp.resource('rimworld:///api/v1/world/caravan/path?caravan_id={caravan_id}')
def get_world_caravan_path(caravan_id: int | None = None) -> dict[str, object]:

    """Description: Retrieves the current movement status and planned path for a specific world caravan.
    Args: caravan_id (int | None): Possible values: any integer accepted by the API.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": {
                "id": "<int>",
                "moving": "<bool>",
                "current_tile": "<int>",
                "next_tile": "<int>",
                "progress": "<float>",
                "destination_tile": "<int>",
                "path": [
                    "<int>",
                    "<int>",
                    "<int>",
                    "<int>"
                ]
            },
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v1/world/caravan/path", query={"caravan_id": caravan_id}, json_body=None)

@mcp.resource('rimworld:///api/v1/world/settlements')
def get_world_settlements() -> dict[str, object]:

    """Description: Retrieves a list of all permanent settlements (bases) on the world map. This includes the player's colonies and other faction bases. Useful for finding trade partners or raid targets.
    Args: None.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": [
                {
                    "id": "<int>",
                    "name": "<string>",
                    "tile": "<int>",
                    "faction": {
                        "load_id": "<int>",
                        "def_name": "<string>",
                        "name": "<string>",
                        "is_player": "<bool>",
                        "leader_title": "<string>",
                        "leader_id": "<int>"
                    }
                },
                {
                    "id": "<int>",
                    "name": "<string>",
                    "tile": "<int>",
                    "faction": {
                        "load_id": "<int>",
                        "def_name": "<string>",
                        "name": "<string>",
                        "is_player": "<bool>",
                        "leader_title": "<string>",
                        "leader_id": "<int>"
                    }
                },
                {
                    "id": "<int>",
                    "name": "<string>",
                    "tile": "<int>",
                    "faction": {
                        "load_id": "<int>",
                        "def_name": "<string>",
                        "name": "<string>",
                        "is_player": "<bool>",
                        "leader_title": "<string>",
                        "leader_id": "<int>"
                    }
                },
                {
                    "id": "<int>",
                    "name": "<string>",
                    "tile": "<int>",
                    "faction": {
                        "load_id": "<int>",
                        "def_name": "<string>",
                        "name": "<string>",
                        "is_player": "<bool>",
                        "leader_title": "<string>",
                        "leader_id": "<int>"
                    }
                }
            ],
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v1/world/settlements", query=None, json_body=None)

@mcp.resource('rimworld:///api/v1/world/player/settlements')
def get_world_player_settlements() -> dict[str, object]:

    """Description: Retrieves a list of all settlements belonging to the player's faction.
    Args: None.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": [
                {
                    "id": "<int>",
                    "name": "<string>",
                    "tile": "<int>",
                    "faction": {
                        "load_id": "<int>",
                        "def_name": "<string>",
                        "name": "<string>",
                        "is_player": "<bool>"
                    }
                }
            ],
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v1/world/player/settlements", query=None, json_body=None)

@mcp.resource('rimworld:///api/v1/world/sites')
def get_world_sites() -> dict[str, object]:

    """Description: Retrieves a list of temporary world sites. This includes quest locations, bandit camps, item stashes, ambushes, and other event-generated locations.
    Args: None.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": [
                {
                    "id": "<int>",
                    "name": "<string>",
                    "tile": "<int>",
                    "faction": {
                        "load_id": "<int>",
                        "def_name": "<string>",
                        "name": "<string>",
                        "is_player": "<bool>",
                        "leader_title": "<string>",
                        "leader_id": "<int>"
                    }
                },
                {
                    "id": "<int>",
                    "name": "<string>",
                    "tile": "<int>",
                    "faction": {
                        "load_id": "<int>",
                        "def_name": "<string>",
                        "name": "<string>",
                        "is_player": "<bool>",
                        "leader_title": "<string>",
                        "leader_id": "<int>"
                    }
                }
            ],
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v1/world/sites", query=None, json_body=None)

@mcp.resource('rimworld:///api/v1/world/tile?id={id}')
def get_world_tile(id: int | None = None) -> dict[str, object]:

    """Description: Retrieves detailed ecological and geographical information about a specific world hex (tile) based on its ID. Returns biome, temperature, elevation, and road/river data.
    Args: id (int | None): Possible values: any integer accepted by the API.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": {
                "id": "<int>",
                "biome": "<string>",
                "elevation": "<float>",
                "temperature": "<float>",
                "rainfall": "<float>",
                "hilliness": "<string>",
                "roads": [
                    "<string>",
                    "<string>"
                ]
            },
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v1/world/tile", query={"id": id}, json_body=None)

@mcp.resource('rimworld:///api/v1/world/tile/coordinates?id={id}')
def get_world_tile_coordinates(id: int | None = None) -> dict[str, object]:

    """Description: Retrieves the latitude and longitude for a specific tile ID.
    Args: id (int | None): Possible values: any integer accepted by the API.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": {
                "lat": "<float>",
                "lon": "<float>"
            },
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v1/world/tile/coordinates", query={"id": id}, json_body=None)

@mcp.resource('rimworld:///api/v1/world/tile/details?id={id}')
def get_world_tile_details(id: int | None = None) -> dict[str, object]:

    """Description: Retrieves detailed information about a specific tile.
    Args: id (int | None): Possible values: any integer accepted by the API.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": {
                "id": "<int>",
                "biome": "<string>",
                "elevation": "<float>",
                "temperature": "<float>",
                "rainfall": "<float>",
                "hilliness": "<string>",
                "roads": [
                    "<string>",
                    "<string>"
                ],
                "rivers": [
                    "<string>",
                    "<string>"
                ],
                "lat": "<float>",
                "lon": "<float>",
                "is_polluted": "<bool>",
                "pollution": "<float>",
                "time_zone": "<string>",
                "forageability": "<float>",
                "growing_period": "<string>",
                "movement_difficulty": "<float>",
                "stone_types": [
                    "<string>",
                    "<string>"
                ]
            },
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v1/world/tile/details", query={"id": id}, json_body=None)

@mcp.resource('rimworld:///api/v1/world/grid')
def get_world_grid() -> dict[str, object]:

    """Description: Retrieves the entire world grid, returning a list of all tiles with their basic information.
    Args: None.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": [
                {
                    "id": "<int>",
                    "biome": "<string>",
                    "elevation": "<float>",
                    "temperature": "<float>",
                    "rainfall": "<float>",
                    "hilliness": "<string>",
                    "roads": [
                        "<string>",
                        "<string>"
                    ],
                    "rivers": [
                        "<string>",
                        "<string>"
                    ],
                    "lat": "<float>",
                    "lon": "<float>",
                    "is_polluted": "<bool>",
                    "pollution": "<float>"
                }
            ],
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v1/world/grid", query=None, json_body=None)

@mcp.resource('rimworld:///api/v1/world/grid/area?tile_id={tile_id}&radius={radius}')
def get_world_grid_area(tile_id: int | None = None, radius: int | None = None) -> dict[str, object]:

    """Description: Retrieves a list of world tiles within a specified radius of a center tile.
    Args: tile_id (int | None): Possible values: any integer accepted by the API. radius (int | None): Possible values: any integer accepted by the API.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": [
                {
                    "id": "<int>",
                    "biome": "<string>",
                    "elevation": "<float>",
                    "temperature": "<float>",
                    "rainfall": "<float>",
                    "hilliness": "<string>",
                    "roads": [
                        "<any>"
                    ],
                    "rivers": [
                        "<any>"
                    ],
                    "lat": "<float>",
                    "lon": "<float>",
                    "is_polluted": "<bool>",
                    "pollution": "<float>"
                }
            ],
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v1/world/grid/area", query={"tile_id": tile_id, "radius": radius}, json_body=None)

@mcp.resource('rimworld:///api/v1/item/image?name={name}')
def get_item_image(name: str | None = None) -> dict[str, object]:

    """Description: Retrieves a base64-encoded image of a specific in-game item.
    Args: name (str | None): Possible values: any string accepted by the API.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": {
                "result": "<string>",
                "image_base64": "<string>"
            },
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v1/item/image", query={"name": name}, json_body=None)

@mcp.resource('rimworld:///api/v1/terrain/image?name={name}')
def get_terrain_image(name: str | None = None) -> dict[str, object]:

    """Description: Retrieves the texture image for a specific terrain definition in Base64 format. The `name` parameter corresponds to the `defName` of the terrain (e.g., `Soil`, `WaterDeep`, `Sand`).
    Args: name (str | None): Possible values: any string accepted by the API.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": {
                "name": "<string>",
                "image_base64": "<string>"
            },
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v1/terrain/image", query={"name": name}, json_body=None)

@mcp.tool()
def post_item_image(name: str | None = None) -> dict[str, object]:

    """Description: Retrieves a base64-encoded image of a specific in-game item.
    Args: name (str | None): Possible values: any string accepted by the API.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": {
                "result": "<string>",
                "image_base64": "<string>"
            },
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('POST', "/api/v1/item/image", query={"name": name}, json_body=None)

@mcp.tool()
def post_lords_create(
    faction: str,
    pawn_ids: list[int],
    job_type: str,
    target_ids: list[int],
) -> dict[str, object]:

    """Description: Creates a new AI Lord with a specified job.
    Args: faction (str): Possible values: any faction def name string accepted by the API. pawn_ids (list[int]): Possible values: list of pawn ids to include in the lord. job_type (str): Possible values: any lord job type string accepted by the API. target_ids (list[int]): Possible values: list of target ids used by the selected job_type.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema:
        {
            "faction": "<string>",
            "pawn_ids": [
                "<int>"
            ],
            "job_type": "<string>",
            "target_ids": [
                "<int>"
            ]
        }
    Response schema:
        {
            "success": "<bool>",
            "data": {
                "lord_id": "<int>",
                "member_count": "<int>"
            },
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    payload = {
        "faction": faction,
        "pawn_ids": pawn_ids,
        "job_type": job_type,
        "target_ids": target_ids,
    }
    return _rimapi_request('POST', "/api/v1/lords/create", query=None, json_body=payload)

@mcp.resource('rimworld:///api/v1/maps')
def get_maps() -> dict[str, object]:

    """Description: Retrieves a list of all currently loaded maps in the game session.
    Args: None.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": [
                {
                    "id": "<int>",
                    "index": "<int>",
                    "seed": "<int>",
                    "faction_id": "<string>",
                    "is_player_home": "<bool>",
                    "is_pocket_map": "<bool>",
                    "is_temp_incident_map": "<bool>",
                    "size": "<string>"
                }
            ],
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v1/maps", query=None, json_body=None)

@mcp.resource('rimworld:///api/v1/map/things?map_id={map_id}')
def get_map_things(map_id: int | None = None) -> dict[str, object]:

    """Description: Returns a comprehensive list of all objects (things) present on the current map.
    Args: map_id (int | None): Possible values: any integer accepted by the API.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": [
                {
                    "thing_id": "<int>",
                    "def_name": "<string>",
                    "label": "<string>",
                    "categories": [
                        "<string>"
                    ],
                    "position": {
                        "x": "<int>",
                        "y": "<int>",
                        "z": "<int>"
                    },
                    "stack_count": "<int>",
                    "market_value": "<float>",
                    "is_forbidden": "<bool>",
                    "quality": "<int>",
                    "hit_points": "<int>",
                    "max_hit_points": "<int>"
                },
                {
                    "thing_id": "<int>",
                    "def_name": "<string>",
                    "label": "<string>",
                    "categories": [
                        "<string>"
                    ],
                    "position": {
                        "x": "<int>",
                        "y": "<int>",
                        "z": "<int>"
                    },
                    "stack_count": "<int>",
                    "market_value": "<float>",
                    "is_forbidden": "<bool>",
                    "quality": "<int>",
                    "hit_points": "<int>",
                    "max_hit_points": "<int>"
                },
                "<null>"
            ],
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v1/map/things", query={"map_id": map_id}, json_body=None)

@mcp.tool()
def get_map_things_at(payload: dict[str, object]) -> dict[str, object]:

    """Description: Returns a list of things located at a specific single cell coordinate. **Note:** Unlike standard GET requests, this endpoint requires a JSON body containing the coordinates.
    Args: payload (dict[str, object]): Possible values: JSON object matching the API schema.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema:
        {
            "map_id": "<int>",
            "position": {
                "x": "<int>",
                "y": "<int>",
                "z": "<int>"
            }
        }
    Response schema:
        {
            "success": "<bool>",
            "data": [
                {
                    "thing_id": "<int>",
                    "def_name": "<string>",
                    "label": "<string>",
                    "position": {
                        "x": "<int>",
                        "y": "<int>",
                        "z": "<int>"
                    },
                    "stack_count": "<int>"
                }
            ],
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v1/map/things-at", query=None, json_body=payload)

@mcp.resource('rimworld:///api/v1/map/things/radius?map_id={map_id}&x={x}&z={z}&radius={radius}')
def get_map_things_radius(map_id: int | None = None, x: int | None = None, z: int | None = None, radius: int | None = None) -> dict[str, object]:

    """Description: Returns a list of all things found within a specified radius around a center point. Useful for finding nearby resources or enemies.
    Args: map_id (int | None): Possible values: any integer accepted by the API. x (int | None): Possible values: any integer accepted by the API. z (int | None): Possible values: any integer accepted by the API. radius (int | None): Possible values: any integer accepted by the API.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": [
                {
                    "thing_id": "<int>",
                    "def_name": "<string>",
                    "label": "<string>",
                    "position": {
                        "x": "<int>",
                        "y": "<int>",
                        "z": "<int>"
                    },
                    "stack_count": "<int>"
                },
                {
                    "thing_id": "<int>",
                    "def_name": "<string>",
                    "label": "<string>",
                    "position": {
                        "x": "<int>",
                        "y": "<int>",
                        "z": "<int>"
                    },
                    "stack_count": "<int>"
                }
            ],
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v1/map/things/radius", query={"map_id": map_id, "x": x, "z": z, "radius": radius}, json_body=None)

@mcp.resource('rimworld:///api/v1/map/plants?map_id={map_id}')
def get_map_plants(map_id: int | None = None) -> dict[str, object]:

    """Description: Returns a list of all plants located on the specified map. This includes wild plants (trees, bushes, grass) and sown crops.
    Args: map_id (int | None): Possible values: any integer accepted by the API.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": [
                {
                    "thing_id": "<int>",
                    "def_name": "<string>",
                    "label": "<string>",
                    "position": {
                        "x": "<int>",
                        "y": "<int>",
                        "z": "<int>"
                    },
                    "growth": "<float>"
                },
                {
                    "thing_id": "<int>",
                    "def_name": "<string>",
                    "label": "<string>",
                    "position": {
                        "x": "<int>",
                        "y": "<int>",
                        "z": "<int>"
                    },
                    "growth": "<float>"
                }
            ],
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v1/map/plants", query={"map_id": map_id}, json_body=None)

@mcp.resource('rimworld:///api/v1/map/weather?map_id={map_id}')
def get_map_weather(map_id: int | None = None) -> dict[str, object]:

    """Description: Retrieves the current weather conditions and temperature for the currently active map (the map the player is viewing).
    Args: map_id (int | None): Possible values: any integer accepted by the API.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": {
                "weather": "<string>",
                "temperature": "<float>"
            },
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v1/map/weather", query={"map_id": map_id}, json_body=None)

@mcp.resource('rimworld:///api/v1/map/power/info?map_id={map_id}')
def get_map_power_info(map_id: int | None = None) -> dict[str, object]:

    """Description: Provides detailed information about the power grid on the current map, including generators, batteries, consumers, network balance, and power flow status.
    Args: map_id (int | None): Possible values: any integer accepted by the API.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": {
                "produce_power_buildings": [
                    "<any>"
                ],
                "consume_power_buildings": [
                    "<any>"
                ],
                "store_power_buildings": [
                    "<any>"
                ],
                "current_power": "<int>",
                "total_possible_power": "<int>",
                "currently_stored_power": "<int>",
                "total_power_storage": "<int>",
                "total_consumption": "<int>",
                "consumption_power_on": "<int>"
            },
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v1/map/power/info", query={"map_id": map_id}, json_body=None)

@mcp.resource('rimworld:///api/v1/map/ore?map_id={map_id}')
def get_map_ore(map_id: int | None = None) -> dict[str, object]:

    """Description: Returns a compressed dictionary of all ore deposits on the map. **Structure:** * Keys are the ore definition names (e.g., "MineableSteel"). * `cells` contains the flattened map indices of the ore. * `hp` contains the current health of the ore block at the corresponding index (parallel arrays).
    Args: map_id (int | None): Possible values: any integer accepted by the API.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": {
                "map_width": "<int>",
                "ores": {
                    "MineableSteel": {
                        "max_hp": "<int>",
                        "cells": [
                            "<int>",
                            "<int>",
                            "<int>"
                        ],
                        "hp": [
                            "<int>",
                            "<int>",
                            "<int>"
                        ]
                    },
                    "MineableGold": {
                        "max_hp": "<int>",
                        "cells": [
                            "<int>"
                        ],
                        "hp": [
                            "<int>"
                        ]
                    }
                }
            },
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v1/map/ore", query={"map_id": map_id}, json_body=None)

@mcp.resource('rimworld:///api/v1/map/animals?map_id={map_id}')
def get_map_animals(map_id: int | None = None) -> dict[str, object]:

    """Description: Retrieves a list of all animals currently present on the active map. This includes both wild animals and tamed/owned animals (pets, livestock, caravan animals).
    Args: map_id (int | None): Possible values: any integer accepted by the API.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": [
                {
                    "id": "<int>",
                    "name": "<string>",
                    "def": "<string>",
                    "faction": "<string>",
                    "position": {
                        "x": "<int>",
                        "y": "<int>",
                        "z": "<int>"
                    },
                    "pregnant": "<bool>"
                },
                {
                    "id": "<int>",
                    "name": "<string>",
                    "def": "<string>",
                    "position": {
                        "x": "<int>",
                        "y": "<int>",
                        "z": "<int>"
                    },
                    "pregnant": "<bool>"
                }
            ],
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v1/map/animals", query={"map_id": map_id}, json_body=None)

@mcp.resource('rimworld:///api/v1/map/creatures/summary?map_id={map_id}')
def get_map_creatures_summary(map_id: int | None = None) -> dict[str, object]:

    """Description: Returns a summarized count and classification of all creatures (pawns) on the current map.
    Args: map_id (int | None): Possible values: any integer accepted by the API.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": {
                "colonists_count": "<int>",
                "prisoners_count": "<int>",
                "enemies_count": "<int>",
                "animals_count": "<int>",
                "insectoids_count": "<int>",
                "mechanoids_count": "<int>"
            },
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v1/map/creatures/summary", query={"map_id": map_id}, json_body=None)

@mcp.resource('rimworld:///api/v1/map/farm/summary?map_id={map_id}')
def get_map_farm_summary(map_id: int | None = None) -> dict[str, object]:

    """Description: Retrieves a summary of all farming activities on the current map, including planted crops, growth stages, soil fertility, and expected yield.
    Args: map_id (int | None): Possible values: any integer accepted by the API.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": {
                "total_growing_zones": "<int>",
                "total_plants": "<int>",
                "total_expected_yield": "<int>",
                "total_infected_plants": "<int>",
                "growth_progress_average": "<float>",
                "crop_types": [
                    "<any>"
                ]
            },
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v1/map/farm/summary", query={"map_id": map_id}, json_body=None)

@mcp.resource('rimworld:///api/v1/map/zone/growing?map_id={map_id}')
def get_map_zone_growing(map_id: int | None = None) -> dict[str, object]:

    """Description: Returns detailed information about all growing zones on the map, including their plant types, growth progress, and zone settings.
    Args: map_id (int | None): Possible values: any integer accepted by the API.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v1/map/zone/growing", query={"map_id": map_id}, json_body=None)

@mcp.resource('rimworld:///api/v1/map/zones?map_id={map_id}')
def get_map_zones(map_id: int | None = None) -> dict[str, object]:

    """Description: Retrieves a list of all defined zones and areas on the active map. Zones are player-designated and areas are specific purposes layouts, such as roof build, clear pollution, etc.
    Args: map_id (int | None): Possible values: any integer accepted by the API.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": {
                "zones": [
                    "<any>"
                ],
                "areas": [
                    {
                        "id": "<int>",
                        "cells_count": "<int>",
                        "label": "<string>",
                        "base_label": "<string>",
                        "type": "<string>"
                    },
                    {
                        "id": "<int>",
                        "cells_count": "<int>",
                        "label": "<string>",
                        "base_label": "<string>",
                        "type": "<string>"
                    },
                    {
                        "id": "<int>",
                        "cells_count": "<int>",
                        "label": "<string>",
                        "base_label": "<string>",
                        "type": "<string>"
                    },
                    {
                        "id": "<int>",
                        "cells_count": "<int>",
                        "label": "<string>",
                        "base_label": "<string>",
                        "type": "<string>"
                    },
                    {
                        "id": "<int>",
                        "cells_count": "<int>",
                        "label": "<string>",
                        "base_label": "<string>",
                        "type": "<string>"
                    },
                    {
                        "id": "<int>",
                        "cells_count": "<int>",
                        "label": "<string>",
                        "base_label": "<string>",
                        "type": "<string>"
                    }
                ]
            },
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v1/map/zones", query={"map_id": map_id}, json_body=None)

@mcp.resource('rimworld:///api/v1/map/rooms?map_id={map_id}')
def get_map_rooms(map_id: int | None = None) -> dict[str, object]:

    """Description: Retrieves a list of all colonists in the player's faction, including their skills, traits, health, mood, and current activities.
    Args: map_id (int | None): Possible values: any integer accepted by the API.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": {
                "rooms": [
                    {
                        "id": "<int>",
                        "role_label": "<string>",
                        "temperature": "<float>",
                        "cells_count": "<int>",
                        "touches_map_edge": "<bool>",
                        "is_prison_cell": "<bool>",
                        "is_doorway": "<bool>",
                        "open_roof_count": "<int>",
                        "contained_beds_ids": [
                            "<any>"
                        ]
                    },
                    {
                        "id": "<int>",
                        "role_label": "<string>",
                        "temperature": "<float>",
                        "cells_count": "<int>",
                        "touches_map_edge": "<bool>",
                        "is_prison_cell": "<bool>",
                        "is_doorway": "<bool>",
                        "open_roof_count": "<int>",
                        "contained_beds_ids": [
                            "<int>"
                        ]
                    }
                ]
            },
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v1/map/rooms", query={"map_id": map_id}, json_body=None)

@mcp.resource('rimworld:///api/v1/map/terrain?map_id={map_id}')
def get_map_terrain(map_id: int | None = None) -> dict[str, object]:

    """Description: Returns the full terrain and floor grid data for the specified map. **Note on Data Format:** To optimize bandwidth, this endpoint uses **Run-Length Encoding (RLE)** and **Palette Mapping**. - `palette`: A list of unique terrain definitions (e.g., "Soil", "WaterDeep"). - `grid`: A compressed list of integers representing the map cells. Format is pairs of `[count, palette_index]`. Example decoding: A grid `[10, 0, 5, 2]` means "10 cells of palette[0], followed by 5 cells of palette[2]".
    Args: map_id (int | None): Possible values: any integer accepted by the API.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": {
                "width": "<int>",
                "height": "<int>",
                "palette": [
                    "<string>",
                    "<string>",
                    "<string>",
                    "<string>"
                ],
                "grid": [
                    "<int>",
                    "<int>",
                    "<int>",
                    "<int>",
                    "<int>",
                    "<int>",
                    "<int>",
                    "<int>"
                ],
                "floor_palette": [
                    "<string>",
                    "<string>"
                ],
                "floor_grid": [
                    "<int>",
                    "<int>",
                    "<int>",
                    "<int>",
                    "<int>",
                    "<int>"
                ]
            },
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v1/map/terrain", query={"map_id": map_id}, json_body=None)

@mcp.resource('rimworld:///api/v1/map/fog-grid?map_id={map_id}')
def get_map_fog_grid(map_id: int | None = None) -> dict[str, object]:

    """Description: Retrieves the visibility (fog of war) grid for the current map. The `fog_data` is a flat string representation of the grid where `Index = (z * Width) + x`.
    Args: map_id (int | None): Possible values: any integer accepted by the API.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": {
                "map_id": "<int>",
                "width": "<int>",
                "height": "<int>",
                "fog_data": "<string>"
            },
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v1/map/fog-grid", query={"map_id": map_id}, json_body=None)

@mcp.resource('rimworld:///api/v1/map/buildings?map_id={map_id}')
def get_map_buildings(map_id: int | None = None) -> dict[str, object]:

    """Description: Retrieves a comprehensive list of all buildings and structures present on the active map.
    Args: map_id (int | None): Possible values: any integer accepted by the API.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": [
                {
                    "id": "<int>",
                    "def": "<string>",
                    "label": "<string>",
                    "position": {
                        "x": "<int>",
                        "y": "<int>",
                        "z": "<int>"
                    },
                    "type": "<string>"
                }
            ],
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v1/map/buildings", query={"map_id": map_id}, json_body=None)

@mcp.resource('rimworld:///api/v1/map/building/info?map_id={map_id}&id={id}')
def get_map_building_info(map_id: int | None = None, id: int | None = None) -> dict[str, object]:

    """Description: Retrieves detailed information about a specific building on the active map, given its unique identifier.
    Args: map_id (int | None): Possible values: any integer accepted by the API. id (int | None): Possible values: any integer accepted by the API.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v1/map/building/info", query={"map_id": map_id, "id": id}, json_body=None)

@mcp.tool()
def post_map_weather_change(map_id: int | None = None, name: str | None = None) -> dict[str, object]:

    """Description: Manually changes the current weather conditions on the active map.
    Args: map_id (int | None): Possible values: any integer accepted by the API. name (str | None): Possible values: any string accepted by the API.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('POST', "/api/v1/map/weather/change", query={"map_id": map_id, "name": name}, json_body=None)

@mcp.tool()
def post_map_destroy_corpses() -> dict[str, object]:

    """Description: Destroys all corpses on the map.
    Args: None.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema: None."""

    return _rimapi_request('POST', "/api/v1/map/destroy/corpses", query=None, json_body=None)

@mcp.tool()
def post_map_destroy_forbidden() -> dict[str, object]:

    """Description: Destroys all forbidden items on the map.
    Args: None.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema: None."""

    return _rimapi_request('POST', "/api/v1/map/destroy/forbidden", query=None, json_body=None)

@mcp.tool()
def post_map_destroy_rect(payload: dict[str, object]) -> dict[str, object]:

    """Description: Destroys all things within a specified rectangle on the map.
    Args: payload (dict[str, object]): Possible values: JSON object matching the API schema.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema:
        {
            "map_id": "<int>",
            "point_a": {
                "x": "<int>",
                "y": "<int>",
                "z": "<int>"
            },
            "point_b": {
                "x": "<int>",
                "y": "<int>",
                "z": "<int>"
            }
        }
    Response schema:
        {
            "success": "<bool>",
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('POST', "/api/v1/map/destroy/rect", query=None, json_body=payload)

@mcp.tool()
def post_map_repair_positions() -> dict[str, object]:

    """Description: Repairs items placed on provided list of positions.
    Args: None.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema: None."""

    return _rimapi_request('POST', "/api/v1/map/repair/positions", query=None, json_body=None)

@mcp.tool()
def post_map_repair_rect(payload: dict[str, object]) -> dict[str, object]:

    """Description: Repairs all repairable items within a specified rectangle on the map.
    Args: payload (dict[str, object]): Possible values: JSON object matching the API schema.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema:
        {
            "map_id": "<int>",
            "point_a": {
                "x": "<int>",
                "y": "<int>",
                "z": "<int>"
            },
            "point_b": {
                "x": "<int>",
                "y": "<int>",
                "z": "<int>"
            }
        }
    Response schema:
        {
            "success": "<bool>",
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('POST', "/api/v1/map/repair/rect", query=None, json_body=payload)

@mcp.tool()
def post_map_droppod(payload: dict[str, object]) -> dict[str, object]:

    """Description: Spawns a drop pod at a specified position with given contents.
    Args: payload (dict[str, object]): Possible values: JSON object matching the API schema.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema:
        {
            "map_id": "<int>",
            "position": {
                "x": "<int>",
                "y": "<int>",
                "z": "<int>"
            },
            "items": [
                {
                    "def_name": "<string>",
                    "quality": "<int>",
                    "count": "<int>"
                }
            ],
            "open_delay": "<bool>"
        }
    Response schema:
        {
            "success": "<bool>",
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('POST', "/api/v1/map/droppod", query=None, json_body=payload)

@mcp.resource('rimworld:///api/v1/map/pawns?mapId={mapId}')
def get_map_pawns(mapId: int | None = None) -> dict[str, object]:

    """Description: Gets a list of all colonists/pawns present on the specified map. Returns key status information like health, mood, and position for each. ``` curl --request GET \ --url 'http://localhost:8765/api/v1/map/pawns?mapId=0' ```
    Args: mapId (int | None): Possible values: any integer accepted by the API.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": [
                {
                    "id": "<int>",
                    "name": "<string>",
                    "gender": "<string>",
                    "age": "<int>",
                    "health": "<float>",
                    "mood": "<float>",
                    "hunger": "<float>",
                    "position": {
                        "x": "<int>",
                        "y": "<int>",
                        "z": "<int>"
                    }
                },
                {
                    "id": "<int>",
                    "name": "<string>",
                    "gender": "<string>",
                    "age": "<int>",
                    "health": "<float>",
                    "mood": "<float>",
                    "hunger": "<float>",
                    "position": {
                        "x": "<int>",
                        "y": "<int>",
                        "z": "<int>"
                    }
                }
            ],
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v1/map/pawns", query={"mapId": mapId}, json_body=None)

@mcp.tool()
def post_order_designate_area(payload: OrderDesignateAreaRequest) -> dict[str, object]:

    """Description: Send command to pawns. Currently supported commands: remove-all (removes all commands), mine, deconstruct, harvest, hunt.
    Args: payload (OrderDesignateAreaRequest): Possible values: JSON object matching the API schema.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema:
        {
            "map_id": "<int>",
            "type": "<enum: remove-all | mine | deconstruct | harvest | hunt | Mine | Deconstruct | Harvest | Hunt>",
            "point_a": {
                "x": "<int>",
                "y": "<int>",
                "z": "<int>"
            },
            "point_b": {
                "x": "<int>",
                "y": "<int>",
                "z": "<int>"
            }
        }
    Response schema:
        {
            "success": "<bool>",
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    try:
        payload_obj = _pydantic_validate(OrderDesignateAreaRequest, payload)
    except Exception as exc:
        return {"ok": False, "status": 400, "raw": str(exc)}
    resp = _rimapi_request('POST', "/api/v1/order/designate/area", query=None, json_body=_pydantic_dump(payload_obj))
    try:
        return _pydantic_dump(_pydantic_validate(_SimpleResponse, resp))
    except Exception:
        return resp

@mcp.tool()
def post_ui_announce() -> dict[str, object]:

    """Description: [OverlayController.ShowAnnouncement](https://github.com/search?q=repo%3AIlyaChichkov%2FRIMAPI+path%3A%2F%28%5E%7C%5C%2F%29OverlayController%5C.cs%24%2F+ShowAnnouncement&type=code)
    Args: None.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema: None."""

    return _rimapi_request('POST', "/api/v1/ui/announce", query=None, json_body=None)

@mcp.resource('rimworld:///api/v1/colonists')
def get_colonists() -> dict[str, object]:

    """Description: Retrieves a list of all colonists in the player's faction, including their skills, traits, health, mood, and current activities.
    Args: None.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": [
                {
                    "id": "<int>",
                    "name": "<string>",
                    "gender": "<string>",
                    "age": "<int>",
                    "health": "<float>",
                    "mood": "<float>",
                    "hunger": "<float>",
                    "position": {
                        "x": "<int>",
                        "y": "<int>",
                        "z": "<int>"
                    }
                },
                {
                    "id": "<int>",
                    "name": "<string>",
                    "gender": "<string>",
                    "age": "<int>",
                    "health": "<float>",
                    "mood": "<float>",
                    "hunger": "<float>",
                    "position": {
                        "x": "<int>",
                        "y": "<int>",
                        "z": "<int>"
                    }
                },
                {
                    "id": "<int>",
                    "name": "<string>",
                    "gender": "<string>",
                    "age": "<int>",
                    "health": "<float>",
                    "mood": "<float>",
                    "hunger": "<float>",
                    "position": {
                        "x": "<int>",
                        "y": "<int>",
                        "z": "<int>"
                    }
                }
            ],
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v1/colonists", query=None, json_body=None)

@mcp.resource('rimworld:///api/v1/colonists/positions')
def get_colonists_positions() -> dict[str, object]:

    """Description: Retrieves the real-time coordinates of all colonists across all maps. **Performance Note:** This endpoint is heavily cached (100ms TTL) and optimized for high-frequency polling. It returns a lightweight DTO containing only essential location data, making it ideal for updating minimaps or live trackers.
    Args: None.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": [
                {
                    "id": "<int>",
                    "map_id": "<int>",
                    "x": "<int>",
                    "z": "<int>"
                },
                {
                    "id": "<int>",
                    "map_id": "<int>",
                    "x": "<int>",
                    "z": "<int>"
                },
                {
                    "id": "<int>",
                    "map_id": "<int>",
                    "x": "<int>",
                    "z": "<int>"
                }
            ],
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v1/colonists/positions", query=None, json_body=None)

@mcp.resource('rimworld:///api/v1/colonist?id={id}')
def get_colonist(id: int | None = None) -> dict[str, object]:

    """Description: Retrieves a info about single colonist in the player's faction.
    Args: id (int | None): Possible values: any integer accepted by the API.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": {
                "id": "<int>",
                "name": "<string>",
                "gender": "<string>",
                "age": "<int>",
                "health": "<float>",
                "mood": "<float>",
                "hunger": "<float>",
                "position": {
                    "x": "<int>",
                    "y": "<int>",
                    "z": "<int>"
                }
            },
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v1/colonist", query={"id": id}, json_body=None)

@mcp.resource('rimworld:///api/v1/colonists/detailed')
def get_colonists_detailed() -> dict[str, object]:

    """Description: Retrieves a detailed list of all colonists in the player's faction, including their skills, traits, health, mood, and current activities.
    Args: None.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": [
                {
                    "colonist": {
                        "id": "<int>",
                        "name": "<string>",
                        "gender": "<string>",
                        "age": "<int>",
                        "health": "<float>",
                        "mood": "<float>",
                        "hunger": "<float>",
                        "position": {
                            "x": "<int>",
                            "y": "<int>",
                            "z": "<int>"
                        }
                    },
                    "body_size": "<float>",
                    "sleep": "<float>",
                    "comfort": "<float>",
                    "beauty": "<float>",
                    "joy": "<float>",
                    "energy": "<float>",
                    "drugs_desire": "<float>",
                    "surrounding_beauty": "<float>",
                    "fresh_air": "<float>",
                    "colonist_work_info": {
                        "job": "<string>",
                        "work_speed": "<float>"
                    },
                    "policies_info": {
                        "food": "<string>",
                        "clothing": "<string>"
                    },
                    "colonist_medical_info": {
                        "in_pain": "<bool>",
                        "bleeding_rate": "<float>"
                    },
                    "social_info": {
                        "marital_status": "<string>"
                    }
                }
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v1/colonists/detailed", query=None, json_body=None)

@mcp.resource('rimworld:///api/v1/colonist/detailed?id={id}')
def get_colonist_detailed(id: int | None = None) -> dict[str, object]:

    """Description: Retrieves detailed info about a single colonist in the player's faction by ID.
    Args: id (int | None): Possible values: any integer accepted by the API.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": {
                "colonist": {
                    "id": "<int>",
                    "name": "<string>",
                    "gender": "<string>",
                    "age": "<int>",
                    "health": "<float>",
                    "mood": "<float>",
                    "hunger": "<float>",
                    "position": {
                        "x": "<int>",
                        "y": "<int>",
                        "z": "<int>"
                    }
                },
                "body_size": "<float>",
                "sleep": "<float>",
                "comfort": "<float>",
                "beauty": "<float>",
                "joy": "<float>",
                "energy": "<float>",
                "drugs_desire": "<float>",
                "surrounding_beauty": "<float>",
                "fresh_air": "<float>",
                "colonist_work_info": {
                    "job": "<string>",
                    "work_speed": "<float>"
                },
                "policies_info": {
                    "food": "<string>",
                    "clothing": "<string>"
                },
                "colonist_medical_info": {
                    "in_pain": "<bool>",
                    "bleeding_rate": "<float>"
                },
                "social_info": {
                    "marital_status": "<string>"
                }
            },
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v1/colonist/detailed", query={"id": id}, json_body=None)

@mcp.resource('rimworld:///api/v2/colonists/detailed')
def get_api_v2_colonists_detailed() -> dict[str, object]:

    """Description: Retrieves a comprehensive list of all colonists with detailed statistics, including needs (sleep, joy, beauty), work priorities, and medical status. Cache Policy This endpoint is cached server-side for **1800 game ticks** (~30 seconds) to reduce performance impact on the game loop.
    Args: None.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": [
                {
                    "pawn": {
                        "id": "<int>",
                        "name": "<string>",
                        "gender": "<string>",
                        "age": "<int>",
                        "health": "<float>",
                        "mood": "<float>",
                        "hunger": "<float>",
                        "position": {
                            "x": "<int>",
                            "y": "<int>",
                            "z": "<int>"
                        }
                    },
                    "detailes": {
                        "body_size": "<float>",
                        "sleep": "<float>",
                        "comfort": "<float>",
                        "beauty": "<float>",
                        "joy": "<float>",
                        "energy": "<float>",
                        "drugs_desire": "<float>",
                        "surrounding_beauty": "<float>",
                        "fresh_air": "<float>",
                        "work_info": {
                            "job": "<string>",
                            "work_speed": "<float>"
                        },
                        "policies_info": {
                            "food": "<string>",
                            "clothing": "<string>"
                        },
                        "medical_info": {
                            "in_pain": "<bool>",
                            "bleeding_rate": "<float>"
                        },
                        "social_info": {
                            "marital_status": "<string>"
                        }
                    }
                }
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v2/colonists/detailed", query=None, json_body=None)

@mcp.resource('rimworld:///api/v2/colonist/detailed?id={id}')
def get_api_v2_colonist_detailed(id: int | None = None) -> dict[str, object]:

    """Description: Retrieves detailed statistics for a single colonist identified by their ID. Unlike the bulk endpoint, this request fetches real-time data without caching.
    Args: id (int | None): Possible values: any integer accepted by the API.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": {
                "pawn": {
                    "id": "<int>",
                    "name": "<string>",
                    "gender": "<string>",
                    "age": "<int>",
                    "health": "<float>",
                    "mood": "<float>",
                    "hunger": "<float>",
                    "position": {
                        "x": "<int>",
                        "y": "<int>",
                        "z": "<int>"
                    }
                },
                "detailes": {
                    "body_size": "<float>",
                    "sleep": "<float>",
                    "comfort": "<float>",
                    "beauty": "<float>",
                    "joy": "<float>",
                    "energy": "<float>",
                    "drugs_desire": "<float>",
                    "surrounding_beauty": "<float>",
                    "fresh_air": "<float>",
                    "work_info": {
                        "job": "<string>",
                        "work_speed": "<float>"
                    },
                    "policies_info": {
                        "food": "<string>",
                        "clothing": "<string>"
                    },
                    "medical_info": {
                        "in_pain": "<bool>",
                        "bleeding_rate": "<float>"
                    },
                    "social_info": {
                        "marital_status": "<string>"
                    }
                }
            },
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v2/colonist/detailed", query={"id": id}, json_body=None)

@mcp.resource('rimworld:///api/v1/colonist/opinion-about?id={id}&other_id={other_id}')
def get_colonist_opinion_about(id: int | None = None, other_id: int | None = None) -> dict[str, object]:

    """Description: Retrieves the opinion of one colonist about another specified colonist. This endpoint provides insight into interpersonal relationships within the colony, returning two integer values: `Opinion` (the opinion of the colonist identified by `id` about the colonist identified by `other_id`) and `OpinionAboutMe` (the opinion of the colonist identified by `other_id` about the colonist identified by `id`).
    Args: id (int | None): Possible values: any integer accepted by the API. other_id (int | None): Possible values: any integer accepted by the API.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": {
                "opinion": "<int>",
                "opinion_about_me": "<int>"
            },
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v1/colonist/opinion-about", query={"id": id, "other_id": other_id}, json_body=None)

@mcp.resource('rimworld:///api/v1/colonist/inventory?id={id}')
def get_colonist_inventory(id: int | None = None) -> dict[str, object]:

    """Description: Retrieves a detailed list of all items, apparel, and equipment currently in a colonist's inventory. This includes items carried, worn apparel, and equipped weapons/tools.
    Args: id (int | None): Possible values: any integer accepted by the API.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": {
                "Items": [
                    {
                        "thing_id": "<int>",
                        "def_name": "<string>",
                        "label": "<string>",
                        "categories": [
                            "<string>"
                        ],
                        "position": {
                            "x": "<int>",
                            "y": "<int>",
                            "z": "<int>"
                        },
                        "stack_count": "<int>",
                        "market_value": "<float>",
                        "is_forbidden": "<bool>",
                        "quality": "<int>",
                        "hit_points": "<int>",
                        "max_hit_points": "<int>"
                    }
                ],
                "Apparels": [
                    {
                        "thing_id": "<int>",
                        "def_name": "<string>",
                        "label": "<string>",
                        "categories": [
                            "<string>"
                        ],
                        "position": {
                            "x": "<int>",
                            "y": "<int>",
                            "z": "<int>"
                        },
                        "stack_count": "<int>",
                        "market_value": "<float>",
                        "is_forbidden": "<bool>",
                        "quality": "<int>",
                        "hit_points": "<int>",
                        "max_hit_points": "<int>"
                    }
                ],
                "Equipment": [
                    {
                        "thing_id": "<int>",
                        "def_name": "<string>",
                        "label": "<string>",
                        "categories": [
                            "<string>"
                        ],
                        "position": {
                            "x": "<int>",
                            "y": "<int>",
                            "z": "<int>"
                        },
                        "stack_count": "<int>",
                        "market_value": "<float>",
                        "is_forbidden": "<bool>",
                        "quality": "<int>",
                        "hit_points": "<int>",
                        "max_hit_points": "<int>"
                    }
                ]
            },
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v1/colonist/inventory", query={"id": id}, json_body=None)

@mcp.resource('rimworld:///api/v1/colonist/body/image?id={id}')
def get_colonist_body_image(id: int | None = None) -> dict[str, object]:

    """Description: Retrieves base64-encoded images and color information for a colonist's body and head. This endpoint is useful for rendering or analyzing colonist appearance.
    Args: id (int | None): Possible values: any integer accepted by the API.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": {
                "body_image": "<string>",
                "body_color": "<string>",
                "head_image": "<string>",
                "head_color": "<string>"
            },
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v1/colonist/body/image", query={"id": id}, json_body=None)

@mcp.resource('rimworld:///api/v1/pawn/portrait/image?id={id}&width={width}&height={height}&direction={direction}')
def get_pawn_portrait_image(id: int | None = None, width: int | None = None, height: int | None = None, direction: str | None = None) -> dict[str, object]:

    """Description: Retrieves a base64-encoded portrait image of a specific pawn. This endpoint allows specifying the desired width, height, and viewing direction for the portrait.
    Args: id (int | None): Possible values: any integer accepted by the API. width (int | None): Possible values: any integer accepted by the API. height (int | None): Possible values: any integer accepted by the API. direction (str | None): Possible values: any string accepted by the API.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": {
                "result": "<string>",
                "image_base64": "<string>"
            },
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v1/pawn/portrait/image", query={"id": id, "width": width, "height": height, "direction": direction}, json_body=None)

@mcp.resource('rimworld:///api/v1/trait-def?name={name}')
def get_trait_def(name: str | None = None) -> dict[str, object]:

    """Description: Retrieves detailed information about a specific trait definition. Traits define a pawn's inherent characteristics and can influence their skills, mood, and interactions.
    Args: name (str | None): Possible values: any string accepted by the API.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": {
                "def_name": "<string>",
                "label": "<string>",
                "description": "<string>",
                "degree_datas": [
                    {
                        "label": "<string>",
                        "description": "<string>",
                        "degree": "<int>",
                        "skill_gains": {},
                        "stat_offsets": [
                            "<any>"
                        ],
                        "stat_factors": [
                            {
                                "stat_def_name": "<string>",
                                "value": "<float>"
                            }
                        ]
                    }
                ],
                "conflicting_traits": [
                    "<string>",
                    "<string>",
                    "<string>"
                ],
                "disabled_work_types": [
                    "<any>"
                ],
                "disabled_work_tags": "<string>"
            },
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v1/trait-def", query={"name": name}, json_body=None)

@mcp.resource('rimworld:///api/v1/time-assignments')
def get_time_assignments() -> dict[str, object]:

    """Description: Retrieves a list of all available time assignments that can be set for colonists. These assignments define daily schedules like 'Sleep', 'Work', 'Joy', etc.
    Args: None.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": [
                {
                    "name": "<string>"
                },
                {
                    "name": "<string>"
                },
                {
                    "name": "<string>"
                },
                {
                    "name": "<string>"
                },
                {
                    "name": "<string>"
                }
            ],
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v1/time-assignments", query=None, json_body=None)

@mcp.tool()
def post_colonist_time_assignment(pawn_id: int, hour: int, assignment: str) -> dict[str, object]:

    """Description: Sets or modifies the time assignment (schedule) for one or more colonists. Time assignments in RimWorld define the daily schedule for each colonist, determining when they sleep, work, have recreation, or anything else.
    Args: pawn_id (int): Possible values: any colonist pawn id on the map. hour (int): Possible values: 0-23. assignment (str): Possible values: any time assignment name returned by get_time_assignments (e.g., "Work", "Sleep").
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema:
        {
            "pawn_id": "<int>",
            "hour": "<int>",
            "assignment": "<string>"
        }
    Response schema:
        {
            "success": "<bool>",
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    payload = {"pawn_id": pawn_id, "hour": hour, "assignment": assignment}
    return _rimapi_request('POST', "/api/v1/colonist/time-assignment", query=None, json_body=payload)

@mcp.resource('rimworld:///api/v1/outfits')
def get_outfits() -> dict[str, object]:

    """Description: Retrieves a list of all defined outfits in the game, including their labels and associated item filters. Outfits dictate which apparel colonists will wear based on criteria like type, quality, and hit points.
    Args: None.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": [
                {
                    "Id": "<int>",
                    "Label": "<string>",
                    "Filter": {
                        "allowed_thing_def_names": [
                            "<string>",
                            "<string>",
                            "<string>",
                            "<string>"
                        ],
                        "disallowed_special_filter_def_names": [
                            "<string>"
                        ],
                        "allowed_hit_points_min": "<float>",
                        "allowed_hit_points_max": "<float>",
                        "allowed_quality_min": "<string>",
                        "allowed_quality_max": "<string>",
                        "allowed_hit_points_configurable": "<bool>",
                        "allowed_qualities_configurable": "<bool>"
                    }
                },
                {
                    "id": "<int>",
                    "label": "<string>",
                    "filter": {
                        "allowed_thing_def_names": [
                            "<any>"
                        ],
                        "disallowed_special_filter_def_names": [
                            "<string>"
                        ],
                        "allowed_hit_points_min": "<float>",
                        "allowed_hit_points_max": "<float>",
                        "allowed_quality_min": "<string>",
                        "allowed_quality_max": "<string>",
                        "allowed_hit_points_configurable": "<bool>",
                        "allowed_qualities_configurable": "<bool>"
                    }
                }
            ],
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v1/outfits", query=None, json_body=None)

@mcp.resource('rimworld:///api/v1/work-list')
def get_work_list() -> dict[str, object]:

    """Description: Retrieves a comprehensive list of all defined work types in the game. Work types categorize tasks that colonists can perform, such as 'Hauling', 'Cooking', 'Mining', 'PlantCutting', etc.
    Args: None.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": {
                "work": [
                    "<string>",
                    "<string>",
                    "<string>",
                    "<string>",
                    "<string>",
                    "<string>",
                    "<string>",
                    "<string>",
                    "<string>",
                    "<string>",
                    "<string>",
                    "<string>",
                    "<string>",
                    "<string>",
                    "<string>",
                    "<string>",
                    "<string>",
                    "<string>",
                    "<string>",
                    "<string>",
                    "<string>",
                    "<string>"
                ]
            },
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v1/work-list", query=None, json_body=None)

@mcp.tool()
def post_colonist_work_priority(payload: ColonistWorkPriorityRequest) -> dict[str, object]:

    """Description: Sets or adjusts the work-type priorities for one or more colonists. Work priorities determine which tasks a colonist will perform during their work hours, with each work type (e.g., Firefighting, Construction, Growing, Crafting) assigned a priority level from 1 (highest) to 4 (lowest) or disabled (0).
    Args: payload (ColonistWorkPriorityRequest): Possible values: JSON object matching the API schema.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema:
        {
            "id": "<int>",
            "work": "<string>",
            "priority": "<int>"
        }
    Response schema:
        {
            "success": "<bool>",
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    try:
        payload_obj = _pydantic_validate(ColonistWorkPriorityRequest, payload)
    except Exception as exc:
        return {"ok": False, "status": 400, "raw": str(exc)}
    resp = _rimapi_request('POST', "/api/v1/colonist/work-priority", query=None, json_body=_pydantic_dump(payload_obj))
    try:
        return _pydantic_dump(_pydantic_validate(_SimpleResponse, resp))
    except Exception:
        return resp

@mcp.tool()
def post_colonists_work_priority(payload: list[object]) -> dict[str, object]:

    """Description: Sets or adjusts work-type priorities for multiple colonists in a single request.
    Args: payload (list[object]): Possible values: JSON array matching the API schema.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema:
        [
            {
                "id": "<int>",
                "work": "<string>",
                "priority": "<int>"
            },
            {
                "id": "<int>",
                "work": "<string>",
                "priority": "<int>"
            }
        ]
    Response schema:
        {
            "success": "<bool>",
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('POST', "/api/v1/colonists/work-priority", query=None, json_body=payload)

@mcp.tool()
def post_jobs_make_equip(payload: JobsMakeEquipRequest) -> dict[str, object]:

    """Description: Creates a job for a colonist to equip a specific item from available inventory or the surrounding area. This endpoint queues an immediate "equip" task, instructing the colonist to pick up and wear/wield the designated apparel or weapon.
    Args: payload (JobsMakeEquipRequest): Possible values: JSON object matching the API schema.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema:
        {
            "map_id": "<int>",
            "pawn_id": "<int>",
            "item_id": "<int>"
        }
    Response schema:
        {
            "success": "<bool>",
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    try:
        payload_obj = _pydantic_validate(JobsMakeEquipRequest, payload)
    except Exception as exc:
        return {"ok": False, "status": 400, "raw": str(exc)}
    query = _pydantic_dump(payload_obj)
    resp = _rimapi_request('POST', "/api/v1/jobs/make/equip", query=query, json_body=None)
    try:
        return _pydantic_dump(_pydantic_validate(_SimpleResponse, resp))
    except Exception:
        return resp

@mcp.tool()
def post_pawn_edit_basic(payload: dict[str, object]) -> dict[str, object]:

    """Description: Edits the basic information of a pawn, such as name, gender, and age. ``` curl --request POST \ --url http://localhost:8765/api/v1/pawn/edit/basic \ --header 'content-type: application/json' \ --data '{ "pawn_id": 148, "nick_name": "Ace", "gender": "Male", "biological_age": 25 }' ```
    Args: payload (dict[str, object]): Possible values: JSON object matching the API schema.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema:
        {
            "pawn_id": "<int>",
            "name": "<string>",
            "first_name": "<string>",
            "last_name": "<string>",
            "nick_name": "<string>",
            "gender": "<string>",
            "biological_age": "<int>",
            "chronological_age": "<int>"
        }
    Response schema:
        {
            "success": "<bool>",
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('POST', "/api/v1/pawn/edit/basic", query=None, json_body=payload)

@mcp.tool()
def post_pawn_edit_health(payload: dict[str, object]) -> dict[str, object]:

    """Description: Edits the health of a pawn, allowing to heal injuries or cure diseases. ``` curl --request POST \ --url http://localhost:8765/api/v1/pawn/edit/health \ --header 'content-type: application/json' \ --data '{ "pawn_id": 148, "heal_all_injuries": true, "restore_body_parts": true, "remove_all_diseases": true }' ```
    Args: payload (dict[str, object]): Possible values: JSON object matching the API schema.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema:
        {
            "pawn_id": "<int>",
            "heal_all_injuries": "<bool>",
            "restore_body_parts": "<bool>",
            "remove_all_diseases": "<bool>"
        }
    Response schema:
        {
            "success": "<bool>",
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('POST', "/api/v1/pawn/edit/health", query=None, json_body=payload)

@mcp.tool()
def post_pawn_edit_needs(payload: dict[str, object]) -> dict[str, object]:

    """Description: Edits the needs of a pawn, such as hunger, rest, and mood. Values range from 0.0 to 1.0. ``` curl --request POST \ --url http://localhost:8765/api/v1/pawn/edit/needs \ --header 'content-type: application/json' \ --data '{ "pawn_id": 148, "food": 1.0, "rest": 1.0, "mood": 1.0 }' ```
    Args: payload (dict[str, object]): Possible values: JSON object matching the API schema.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema:
        {
            "pawn_id": "<int>",
            "food": "<float>",
            "rest": "<float>",
            "mood": "<float>"
        }
    Response schema:
        {
            "success": "<bool>",
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('POST', "/api/v1/pawn/edit/needs", query=None, json_body=payload)

@mcp.tool()
def post_pawn_edit_skills(payload: dict[str, object]) -> dict[str, object]:

    """Description: Edits the skills of a pawn, setting the level for specified skills. ``` curl --request POST \ --url http://localhost:8765/api/v1/pawn/edit/skills \ --header 'content-type: application/json' \ --data '{ "pawn_id": 2356, "skills": [ { "skill_name": "Shooting", "level": 20, "passion": 3 } ] }' ```
    Args: payload (dict[str, object]): Possible values: JSON object matching the API schema.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema:
        {
            "pawn_id": "<int>",
            "skills": [
                {
                    "skill_name": "<string>",
                    "level": "<int>",
                    "passion": "<int>"
                },
                {
                    "skill_name": "<string>",
                    "level": "<int>",
                    "passion": "<int>"
                },
                {
                    "skill_name": "<string>",
                    "level": "<int>",
                    "passion": "<int>"
                }
            ]
        }
    Response schema:
        {
            "success": "<bool>",
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('POST', "/api/v1/pawn/edit/skills", query=None, json_body=payload)

@mcp.tool()
def post_pawn_edit_traits(payload: dict[str, object]) -> dict[str, object]:

    """Description: Edits the traits of a pawn, allowing to add or remove traits. ``` curl --request POST \ --url http://localhost:8765/api/v1/pawn/edit/traits \ --header 'content-type: application/json' \ --data '{ "pawn_id": 148, "add_traits": [{ "trait_name": "Cannibal", "degree": 0 }], "remove_traits": ["Wimp"] }' ```
    Args: payload (dict[str, object]): Possible values: JSON object matching the API schema.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema:
        {
            "pawn_id": "<int>",
            "add_traits": [
                {
                    "trait_name": "<string>",
                    "degree": "<int>"
                },
                {
                    "trait_name": "<string>",
                    "degree": "<int>"
                }
            ],
            "remove_traits": [
                "<string>",
                "<string>"
            ]
        }
    Response schema:
        {
            "success": "<bool>",
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('POST', "/api/v1/pawn/edit/traits", query=None, json_body=payload)

@mcp.tool()
def post_pawn_edit_inventory(payload: dict[str, object]) -> dict[str, object]:

    """Description: Edits the inventory of a pawn, allowing to add or remove items. ``` curl --request POST \ --url http://localhost:8765/api/v1/pawn/edit/inventory \ --header 'content-type: application/json' \ --data '{ "pawn_id": 148, "clear_inventory": true, "add_items": [{ "def_name": "MealSimple", "count": 10 }] }' ```
    Args: payload (dict[str, object]): Possible values: JSON object matching the API schema.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema:
        {
            "pawn_id": "<int>",
            "drop_inventory": "<bool>",
            "clear_inventory": "<bool>",
            "add_items": [
                {
                    "def_name": "<string>",
                    "count": "<int>"
                },
                {
                    "def_name": "<string>",
                    "count": "<int>"
                }
            ]
        }
    Response schema:
        {
            "success": "<bool>",
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('POST', "/api/v1/pawn/edit/inventory", query=None, json_body=payload)

@mcp.tool()
def post_pawn_edit_apparel(payload: dict[str, object]) -> dict[str, object]:

    """Description: Edits the apparel of a pawn. Useful for stripping prisoners or disarming enemies. ``` curl --request POST \ --url http://localhost:8765/api/v1/pawn/edit/apparel \ --header 'content-type: application/json' \ --data '{ "pawn_id": 148, "drop_apparel": true, "drop_weapons": true }' ```
    Args: payload (dict[str, object]): Possible values: JSON object matching the API schema.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema:
        {
            "pawn_id": "<int>",
            "drop_apparel": "<bool>",
            "drop_weapons": "<bool>"
        }
    Response schema:
        {
            "success": "<bool>",
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('POST', "/api/v1/pawn/edit/apparel", query=None, json_body=payload)

@mcp.tool()
def post_pawn_edit_status(payload: dict[str, object]) -> dict[str, object]:

    """Description: Edits the status of a pawn, such as drafting, killing or resurrecting. ``` curl --request POST \ --url http://localhost:8765/api/v1/pawn/edit/status \ --header 'content-type: application/json' \ --data '{ "pawn_id": 148, "is_drafted": true }' ```
    Args: payload (dict[str, object]): Possible values: JSON object matching the API schema.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema:
        {
            "pawn_id": "<int>",
            "is_drafted": "<bool>",
            "kill": "<bool>",
            "resurrect": "<bool>"
        }
    Response schema:
        {
            "success": "<bool>",
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('POST', "/api/v1/pawn/edit/status", query=None, json_body=payload)

@mcp.tool()
def post_pawn_edit_position(payload: dict[str, object]) -> dict[str, object]:

    """Description: Edits the position of a pawn, teleporting it to a new location. ``` curl --request POST \ --url http://localhost:8765/api/v1/pawn/edit/position \ --header 'content-type: application/json' \ --data '{ "pawn_id": 148, "position": { "x": 100, "z": 100 } }' ```
    Args: payload (dict[str, object]): Possible values: JSON object matching the API schema.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema:
        {
            "pawn_id": "<int>",
            "map_id": "<string>",
            "position": {
                "x": "<int>",
                "y": "<int>",
                "z": "<int>"
            }
        }
    Response schema:
        {
            "success": "<bool>",
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('POST', "/api/v1/pawn/edit/position", query=None, json_body=payload)

@mcp.tool()
def post_pawn_edit_faction(payload: dict[str, object]) -> dict[str, object]:

    """Description: Edits the faction of a pawn, for example making a prisoner a colonist. ``` curl --request POST \ --url http://localhost:8765/api/v1/pawn/edit/faction \ --header 'content-type: application/json' \ --data '{ "pawn_id": 148, "make_colonist": true }' ```
    Args: payload (dict[str, object]): Possible values: JSON object matching the API schema.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema:
        {
            "pawn_id": "<int>",
            "set_faction": "<string>",
            "make_colonist": "<bool>",
            "make_prisoner": "<bool>",
            "release_prisoner": "<bool>"
        }
    Response schema:
        {
            "success": "<bool>",
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('POST', "/api/v1/pawn/edit/faction", query=None, json_body=payload)

@mcp.resource('rimworld:///api/v1/pawns/details')
def get_pawns_details() -> dict[str, object]:

    """Description: Gets detailed information about a pawn.
    Args: None.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema: None."""

    return _rimapi_request('GET', "/api/v1/pawns/details", query=None, json_body=None)

@mcp.resource('rimworld:///api/v1/pawns/inventory')
def get_pawns_inventory() -> dict[str, object]:

    """Description: Gets the inventory of a pawn.
    Args: None.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema: None."""

    return _rimapi_request('GET', "/api/v1/pawns/inventory", query=None, json_body=None)

@mcp.tool()
def post_pawn_spawn(payload: dict[str, object]) -> dict[str, object]:

    """Description: Spawns a new pawn.
    Args: payload (dict[str, object]): Possible values: JSON object matching the API schema.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema:
        {
            "pawn_kind": "<string>",
            "faction": "<string>",
            "position": {
                "x": "<int>",
                "y": "<int>",
                "z": "<int>"
            },
            "biological_age": "<int>"
        }
    Response schema:
        {
            "<string>": "<any>"
        }"""

    return _rimapi_request('POST', "/api/v1/pawn/spawn", query=None, json_body=payload)

@mcp.resource('rimworld:///api/v1/research/finished')
def get_research_finished() -> dict[str, object]:

    """Description: Retrieves a list of all research projects that have been successfully completed by the player.
    Args: None.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": {
                "finished_projects": [
                    "<string>",
                    "<string>",
                    "<string>"
                ]
            },
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v1/research/finished", query=None, json_body=None)

@mcp.resource('rimworld:///api/v1/research/tree')
def get_research_tree() -> dict[str, object]:

    """Description: Retrieves the entire research tree, providing a list of all research projects and their details, including prerequisites and tech levels. This can be used to visualize or analyze research progression.
    Args: None.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": {
                "projects": [
                    {
                        "name": "<string>",
                        "label": "<string>",
                        "progress": "<int>",
                        "research_points": "<int>",
                        "description": "<string>",
                        "is_finished": "<bool>",
                        "can_start_now": "<bool>",
                        "player_has_any_appropriate_research_bench": "<bool>",
                        "required_analyzed_thing_count": "<int>",
                        "analyzed_things_completed": "<int>",
                        "tech_level": "<string>",
                        "prerequisites": [
                            "<any>"
                        ],
                        "hidden_prerequisites": [
                            "<any>"
                        ],
                        "required_by_this": [
                            "<string>",
                            "<string>"
                        ],
                        "progress_percent": "<float>"
                    },
                    {
                        "name": "<string>",
                        "label": "<string>",
                        "progress": "<int>",
                        "research_points": "<int>",
                        "description": "<string>",
                        "is_finished": "<bool>",
                        "can_start_now": "<bool>",
                        "player_has_any_appropriate_research_bench": "<bool>",
                        "required_analyzed_thing_count": "<int>",
                        "analyzed_things_completed": "<int>",
                        "tech_level": "<string>",
                        "prerequisites": [
                            "<string>"
                        ],
                        "hidden_prerequisites": [
                            "<any>"
                        ],
                        "required_by_this": [
                            "<string>"
                        ],
                        "progress_percent": "<float>"
                    }
                ]
            },
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v1/research/tree", query=None, json_body=None)

@mcp.resource('rimworld:///api/v1/research/project?name={name}')
def get_research_project(name: str | None = None) -> dict[str, object]:

    """Description: Retrieves detailed information about a specific research project by its name. This includes its progress, prerequisites, tech level, and description.
    Args: name (str | None): Possible values: any string accepted by the API.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": {
                "name": "<string>",
                "label": "<string>",
                "progress": "<int>",
                "research_points": "<int>",
                "description": "<string>",
                "is_finished": "<bool>",
                "can_start_now": "<bool>",
                "player_has_any_appropriate_research_bench": "<bool>",
                "required_analyzed_thing_count": "<int>",
                "analyzed_things_completed": "<int>",
                "tech_level": "<string>",
                "prerequisites": [
                    "<string>"
                ],
                "hidden_prerequisites": [
                    "<any>"
                ],
                "required_by_this": [
                    "<string>",
                    "<string>"
                ],
                "progress_percent": "<float>"
            },
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "<string>"
        }"""

    return _rimapi_request('GET', "/api/v1/research/project", query={"name": name}, json_body=None)

@mcp.resource('rimworld:///api/v1/research/summary')
def get_research_summary() -> dict[str, object]:

    """Description: Provides a high-level summary of the player's research status, including counts of finished, total, and available projects, and categorization by tech level and research tab.
    Args: None.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": {
                "finished_projects_count": "<int>",
                "total_projects_count": "<int>",
                "available_projects_count": "<int>",
                "by_tech_level": {
                    "neolithic": {
                        "finished": "<int>",
                        "total": "<int>",
                        "percent_complete": "<float>",
                        "projects": [
                            "<string>"
                        ]
                    },
                    "industrial": {
                        "finished": "<int>",
                        "total": "<int>",
                        "percent_complete": "<float>",
                        "projects": [
                            "<string>",
                            "<string>"
                        ]
                    }
                },
                "by_tab": {
                    "basic": {
                        "finished": "<int>",
                        "total": "<int>",
                        "percent_complete": "<float>",
                        "projects": [
                            "<string>",
                            "<string>"
                        ]
                    },
                    "power": {
                        "finished": "<int>",
                        "total": "<int>",
                        "percent_complete": "<float>",
                        "projects": [
                            "<string>"
                        ]
                    }
                }
            },
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v1/research/summary", query=None, json_body=None)

@mcp.tool()
def post_cache_enable() -> dict[str, object]:

    """Description: Enable server caching for endpoint results. When enabled, valid GET requests will be stored in memory to reduce server load and improve response times.
    Args: None.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('POST', "/api/v1/cache/enable", query=None, json_body=None)

@mcp.tool()
def post_cache_disable() -> dict[str, object]:

    """Description: Disable server caching. This forces the server to re-process every request. Useful for debugging or ensuring real-time data accuracy during development.
    Args: None.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('POST', "/api/v1/cache/disable", query=None, json_body=None)

@mcp.resource('rimworld:///api/v1/cache/status')
def get_cache_status() -> dict[str, object]:

    """Description: Retrieves the current status and performance statistics of the API's internal caching system. This endpoint provides visibility into cache utilization, effectiveness, and memory footprint, useful for monitoring and debugging API performance and optimization.
    Args: None.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "enabled": "<bool>",
            "statistics": {
                "total_entries": "<int>",
                "hits": "<int>",
                "misses": "<int>",
                "memory_usage_bytes": "<int>",
                "last_cleanup": "MM,ss,YYYY HH:mm:ss",
                "hit_ratio": "<float>",
                "compiled_delegate_count": "<int>",
                "compiled_delegate_hits": "<int>",
                "compiled_delegate_misses": "<int>"
            }
        }"""

    return _rimapi_request('GET', "/api/v1/cache/status", query=None, json_body=None)

@mcp.tool()
def post_cache_clear() -> dict[str, object]:

    """Description: Manually triggers a complete flush of the caching system. This removes all stored entries and resets runtime statistics.
    Args: None.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "enabled": "<bool>",
            "statistics": {
                "total_entries": "<int>",
                "hits": "<int>",
                "misses": "<int>",
                "memory_usage_bytes": "<int>",
                "last_cleanup": "MM,ss,YYYY HH:mm:ss",
                "hit_ratio": "<float>",
                "compiled_delegate_count": "<int>",
                "compiled_delegate_hits": "<int>",
                "compiled_delegate_misses": "<int>"
            }
        }"""

    return _rimapi_request('POST', "/api/v1/cache/clear", query=None, json_body=None)

@mcp.resource('rimworld:///api/v1/resources/summary?map_id={map_id}')
def get_resources_summary(map_id: int | None = None) -> dict[str, object]:

    """Description: Retrieves a comprehensive summary of all resources present on a specified map, including total item count, total market value, and categorized breakdowns of resources. It also highlights critical resources like food, medicine, and weapons.
    Args: map_id (int | None): Possible values: any integer accepted by the API.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": {
                "total_items": "<int>",
                "total_market_value": "<float>",
                "last_updated": "<string>",
                "categories": [
                    {
                        "category": "<string>",
                        "count": "<int>",
                        "market_value": "<float>"
                    },
                    {
                        "category": "<string>",
                        "count": "<int>",
                        "market_value": "<float>"
                    }
                ],
                "critical_resources": {
                    "food_summary": {
                        "food_total": "<int>",
                        "total_nutrition": "<float>",
                        "meals_count": "<int>",
                        "raw_food_count": "<int>",
                        "rot_status_info": {
                            "nutrition_rotating_soon": "<float>",
                            "nutrition_not_rotating": "<float>",
                            "percentage_rotating_soon": "<float>",
                            "soon_rotting_items": [
                                {
                                    "thing_id": "<int>",
                                    "def_name": "<string>",
                                    "label": "<string>",
                                    "stack_count": "<int>",
                                    "nutrition": "<float>",
                                    "days_until_rot": "<float>",
                                    "hours_until_rot": "<float>"
                                }
                            ],
                            "total_soon_rotting_items": "<int>",
                            "total_soon_rotting_stacks": "<int>"
                        }
                    },
                    "medicine_total": "<int>",
                    "weapon_count": "<int>",
                    "weapon_value": "<float>"
                }
            },
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v1/resources/summary", query={"map_id": map_id}, json_body=None)

@mcp.resource('rimworld:///api/v1/resources/stored?map_id={map_id}')
def get_resources_stored(map_id: int | None = None) -> dict[str, object]:

    """Description: Retrieves a detailed list of all items currently stored on a specified map. Optionally, results can be filtered by resource category. This endpoint provides granular information about each stored item, including its ID, definition name, label, and stack count.
    Args: map_id (int | None): Possible values: any integer accepted by the API.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": {
                "Foods": [
                    {
                        "thing_id": "<int>",
                        "def_name": "<string>",
                        "label": "<string>",
                        "categories": [
                            "<string>"
                        ],
                        "position": {
                            "x": "<int>",
                            "y": "<int>",
                            "z": "<int>"
                        },
                        "stack_count": "<int>",
                        "market_value": "<float>",
                        "is_forbidden": "<bool>",
                        "quality": "<int>",
                        "hit_points": "<int>",
                        "max_hit_points": "<int>"
                    },
                    {
                        "thing_id": "<int>",
                        "def_name": "<string>",
                        "label": "<string>",
                        "categories": [
                            "<string>"
                        ],
                        "position": {
                            "x": "<int>",
                            "y": "<int>",
                            "z": "<int>"
                        },
                        "stack_count": "<int>",
                        "market_value": "<float>",
                        "is_forbidden": "<bool>",
                        "quality": "<int>",
                        "hit_points": "<int>",
                        "max_hit_points": "<int>"
                    }
                ],
                "resources_raw": [
                    {
                        "thing_id": "<int>",
                        "def_name": "<string>",
                        "label": "<string>",
                        "categories": [
                            "<string>"
                        ],
                        "position": {
                            "x": "<int>",
                            "y": "<int>",
                            "z": "<int>"
                        },
                        "stack_count": "<int>",
                        "market_value": "<float>",
                        "is_forbidden": "<bool>",
                        "quality": "<int>",
                        "hit_points": "<int>",
                        "max_hit_points": "<int>"
                    }
                ]
            },
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v1/resources/stored", query={"map_id": map_id}, json_body=None)

@mcp.resource('rimworld:///api/v1/resources/storages/summary?map_id={map_id}')
def get_resources_storages_summary(map_id: int | None = None) -> dict[str, object]:

    """Description: Provides a summary of all storage areas (stockpiles and dumping grounds) on a specified map, including the total number of stockpiles, total cells, used cells, and utilization percentage.
    Args: map_id (int | None): Possible values: any integer accepted by the API.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": {
                "total_stockpiles": "<int>",
                "total_cells": "<int>",
                "used_cells": "<int>",
                "utilization_percent": "<int>"
            },
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v1/resources/storages/summary", query={"map_id": map_id}, json_body=None)

@mcp.tool()
def post_item_spawn(payload: dict[str, object]) -> dict[str, object]:

    """Description: Spawn an item on the map at selected position.
    Args: payload (dict[str, object]): Possible values: JSON object matching the API schema.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema:
        {
            "def_name": "<string>",
            "stuff_def_name": "<string>",
            "quality": "<string>",
            "amount": "<int>",
            "x": "<int>",
            "z": "<int>"
        }
    Response schema:
        {
            "success": "<bool>",
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('POST', "/api/v1/item/spawn", query=None, json_body=payload)

@mcp.resource('rimworld:///api/v1/item/recipes?def_name={def_name}')
def get_item_recipes(def_name: str | None = None) -> dict[str, object]:

    """Description: Retrieves crafting recipes associated with a specific item. This includes details on ingredients, work amount, required skills, and production stations.
    Args: def_name (str | None): Possible values: any string accepted by the API.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": {
                "item_def_name": "<string>",
                "item_label": "<string>",
                "recipes": [
                    {
                        "recipe_def_name": "<string>",
                        "label": "<string>",
                        "job_string": "<string>",
                        "work_amount": "<float>",
                        "work_time_seconds": "<float>",
                        "ingredients": [
                            {
                                "summary": "<string>",
                                "count": "<float>",
                                "is_fixed_item": "<bool>",
                                "allowed_def_names": [
                                    "<string>",
                                    "<string>",
                                    "<string>"
                                ]
                            }
                        ],
                        "produced_at": [
                            {
                                "def_name": "<string>",
                                "label": "<string>"
                            },
                            {
                                "def_name": "<string>",
                                "label": "<string>"
                            },
                            {
                                "def_name": "<string>",
                                "label": "<string>"
                            }
                        ],
                        "skill_requirements": [
                            {
                                "skill": "<string>",
                                "min_level": "<int>"
                            }
                        ],
                        "research_prerequisite": "<null>"
                    }
                ]
            },
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v1/item/recipes", query={"def_name": def_name}, json_body=None)

@mcp.resource('rimworld:///api/v1/item/sources?def_name={def_name}')
def get_item_sources(def_name: str | None = None) -> dict[str, object]:

    """Description: Identifies the various methods by which a specific item can be obtained in the game. This includes flags for broad categories (Mining, Trading, Crafting) and specific details like the names of the ores or plants that produce the item.
    Args: def_name (str | None): Possible values: any string accepted by the API.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": {
                "def_name": "<string>",
                "label": "<string>",
                "thing_categories": [
                    "<string>",
                    "<string>"
                ],
                "can_craft": "<bool>",
                "can_trade": "<bool>",
                "can_harvest": "<bool>",
                "can_mine": "<bool>",
                "can_butcher": "<bool>",
                "crafting_recipes": [
                    "<string>",
                    "<string>",
                    "<string>"
                ],
                "harvested_from": [
                    "<any>"
                ],
                "mined_from": [
                    "<string>"
                ],
                "trade_tags": [
                    "<string>",
                    "<string>"
                ]
            },
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v1/item/sources", query={"def_name": def_name}, json_body=None)

@mcp.resource('rimworld:///api/v1/traders/defs')
def get_traders_defs() -> dict[str, object]:

    """Description: Returns a list of all trader definitions (TraderKindDefs). This includes orbital traders, caravans, and visitors, detailing their stock generation rules, commonality, and whether they buy specific categories of items.
    Args: None.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema: None.
    Response schema:
        {
            "success": "<bool>",
            "data": [
                {
                    "def_name": "<string>",
                    "label": "<string>",
                    "orbital": "<bool>",
                    "visitor": "<bool>",
                    "commonality": "<float>",
                    "items": [
                        {
                            "name": "<string>",
                            "count": "<string>",
                            "price": "<string>"
                        },
                        {
                            "name": "<string>",
                            "count": "<string>"
                        }
                    ],
                    "categories": [
                        {
                            "name": "<string>",
                            "count": "<string>"
                        },
                        {
                            "name": "<string>",
                            "count": "<string>"
                        }
                    ],
                    "tags": [
                        {
                            "name": "<string>",
                            "buys": "<bool>"
                        }
                    ]
                },
                {
                    "def_name": "<string>",
                    "label": "<string>",
                    "orbital": "<bool>",
                    "visitor": "<bool>",
                    "commonality": "<float>",
                    "items": [
                        {
                            "name": "<string>",
                            "count": "<string>"
                        }
                    ],
                    "categories": [
                        {
                            "name": "<string>",
                            "count": "<string>"
                        }
                    ]
                }
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('GET', "/api/v1/traders/defs", query=None, json_body=None)

@mcp.tool()
def post_ui_message(payload: dict[str, object]) -> dict[str, object]:

    """Description: Displays a short message on the screen, similar to in-game notifications.
    Args: payload (dict[str, object]): Possible values: JSON object matching the API schema.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema:
        {
            "text": "<string>"
        }
    Response schema:
        {
            "success": "<bool>",
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('POST', "/api/v1/ui/message", query=None, json_body=payload)

@mcp.tool()
def post_ui_dialog(payload: dict[str, object]) -> dict[str, object]:

    """Description: Displays a dialog window with a specified message and title.
    Args: payload (dict[str, object]): Possible values: JSON object matching the API schema.
    Returns: dict[str, object]: Parsed JSON response from RIMAPI (or a wrapper with status/raw if JSON parsing fails).
    Request schema:
        {
            "text": "<string>",
            "options": [
                {
                    "label": "<string>",
                    "action_id": "<string>",
                    "resolve_tree": "<bool>"
                },
                {
                    "label": "<string>",
                    "action_id": "<string>",
                    "resolve_tree": "<bool>"
                },
                {
                    "label": "<string>",
                    "action_id": "<string>",
                    "resolve_tree": "<bool>"
                }
            ]
        }
    Response schema:
        {
            "success": "<bool>",
            "errors": [
                "<string>"
            ],
            "warnings": [
                "<string>"
            ],
            "timestamp": "MM,ss,YYYY HH:mm:ss"
        }"""

    return _rimapi_request('POST', "/api/v1/ui/dialog", query=None, json_body=payload)

if __name__ == "__main__":
    mcp.run(transport='stdio')
