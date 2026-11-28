"""The shipped blueprints, read and checked by Home Assistant itself.

../tests/test_blueprints.py reads them as text. Here Home Assistant parses
them, and an automation is built from each one with sample inputs and
validated like one saved in the automation editor: triggers, conditions and
actions have to be ones Home Assistant accepts.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from homeassistant.components.automation.config import (
    AUTOMATION_BLUEPRINT_SCHEMA,
    async_validate_config_item,
)
from homeassistant.components.blueprint import models
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component
from homeassistant.util.yaml import load_yaml_dict

BLUEPRINT_DIR = (
    Path(__file__).resolve().parents[1] / "blueprints" / "automation" / "emotionkit"
)
BLUEPRINTS = sorted(BLUEPRINT_DIR.glob("*.yaml"))


def _sample(selector: dict[str, Any]) -> Any:
    """Return a value a user could have picked for an input without default."""
    kind, options = next(iter(selector.items()))
    options = options or {}
    if kind == "entity":
        filters = options.get("filter") or [{}]
        domain = filters[0].get("domain", "light")
        if isinstance(domain, list):
            domain = domain[0]
        entity_id = f"{domain}.test"
        return [entity_id] if options.get("multiple") else entity_id
    if kind == "target":
        return {"entity_id": "light.test"}
    if kind == "device":
        return "0123456789abcdef0123456789abcdef"
    if kind == "text":
        return "media-source://media_source/local/test.mp3"
    raise AssertionError(f"no sample value for a {kind!r} selector; add one here")


def _sample_inputs(inputs: dict[str, Any]) -> dict[str, Any]:
    values: dict[str, Any] = {}
    for key, definition in inputs.items():
        if not isinstance(definition, dict) or "default" in definition:
            continue
        if "selector" not in definition and "input" in definition:
            # An input section.
            values.update(_sample_inputs(definition["input"]))
            continue
        values[key] = _sample(definition["selector"])
    return values


def _load(path: Path) -> models.Blueprint:
    return models.Blueprint(
        load_yaml_dict(str(path)),
        path=path.name,
        expected_domain="automation",
        schema=AUTOMATION_BLUEPRINT_SCHEMA,
    )


def test_there_are_blueprints() -> None:
    assert len(BLUEPRINTS) >= 6


@pytest.mark.parametrize("path", BLUEPRINTS, ids=lambda path: path.name)
async def test_blueprint_is_accepted(hass: HomeAssistant, path: Path) -> None:
    blueprint = await hass.async_add_executor_job(_load, path)
    assert blueprint.name.startswith("EmotionKit: ")
    # None: this Home Assistant is new enough for the blueprint.
    assert blueprint.validate() is None


@pytest.mark.parametrize("path", BLUEPRINTS, ids=lambda path: path.name)
async def test_automation_from_blueprint_is_valid(
    hass: HomeAssistant, path: Path
) -> None:
    assert await async_setup_component(hass, "automation", {})
    blueprint = await hass.async_add_executor_job(_load, path)

    inputs = models.BlueprintInputs(
        blueprint,
        {
            "use_blueprint": {
                "path": path.name,
                "input": _sample_inputs(blueprint.inputs),
            }
        },
    )
    inputs.validate()
    config = inputs.async_substitute()
    config["alias"] = f"Test {path.stem}"

    # Raises when a trigger, a condition or an action is not accepted.
    validated = await async_validate_config_item(hass, "", config)
    assert validated is not None
