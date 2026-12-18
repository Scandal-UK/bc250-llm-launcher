"""Read llama.cpp model presets and optional launcher presentation metadata."""
from __future__ import annotations

from configparser import ConfigParser, Error as ConfigError
from dataclasses import dataclass
import json
from pathlib import Path


@dataclass(frozen=True)
class ModelPreset:
    preset_id: str
    model_path: Path
    context_size: int
    display_name: str
    role: str = "Configured model"
    recommended: bool = False


class ModelConfigError(RuntimeError):
    """The llama.cpp preset file is missing or invalid."""


def load_model_presets(
    config_path: Path,
    metadata_path: Path | None = None,
) -> tuple[ModelPreset, ...]:
    parser = ConfigParser(interpolation=None, strict=True)
    try:
        loaded = parser.read(config_path)
    except (OSError, ConfigError) as error:
        raise ModelConfigError(f"Cannot read model presets: {error}") from error
    if not loaded:
        raise ModelConfigError(f"Model preset file not found: {config_path}")

    metadata = _load_metadata(metadata_path)
    presets = []
    for preset_id in parser.sections():
        if preset_id == "*":
            continue
        values = parser[preset_id]
        model_value = values.get("model", "").strip()
        context_value = values.get("ctx-size", "").strip()
        if not model_value or not context_value:
            raise ModelConfigError(
                f"Preset [{preset_id}] must define model and ctx-size"
            )
        try:
            context_size = int(context_value)
        except ValueError as error:
            raise ModelConfigError(
                f"Preset [{preset_id}] has invalid ctx-size: {context_value}"
            ) from error
        if context_size <= 0:
            raise ModelConfigError(f"Preset [{preset_id}] ctx-size must be positive")

        details = metadata.get(preset_id, {})
        if not isinstance(details, dict):
            raise ModelConfigError(f"Metadata for [{preset_id}] must be a JSON object")
        name = details.get("name")
        role = details.get("role", "Configured model")
        recommended = details.get("recommended", False)
        if name is not None and not isinstance(name, str):
            raise ModelConfigError(f"Metadata name for [{preset_id}] must be text")
        if not isinstance(role, str) or not isinstance(recommended, bool):
            raise ModelConfigError(f"Metadata role/recommended values for [{preset_id}] are invalid")
        model_path = Path(model_value).expanduser()
        presets.append(ModelPreset(
            preset_id=preset_id,
            model_path=model_path,
            context_size=context_size,
            display_name=name or _display_name(model_path),
            role=role,
            recommended=recommended,
        ))

    if not presets:
        raise ModelConfigError(f"No named model presets found in {config_path}")
    return tuple(presets)


def _load_metadata(path: Path | None) -> dict:
    if path is None or not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ModelConfigError(f"Cannot read model metadata: {error}") from error
    if not isinstance(data, dict):
        raise ModelConfigError("Model metadata must be a JSON object")
    return data


def _display_name(model_path: Path) -> str:
    name = model_path.name.removesuffix(".gguf")
    for suffix in ("-00001-of-00002", "-0001-of-0002"):
        name = name.removesuffix(suffix)
    return name.replace("-", " ").replace("_", " ")
