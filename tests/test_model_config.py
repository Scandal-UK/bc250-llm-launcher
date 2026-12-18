import json

import pytest

from bc250_ai.model_config import ModelConfigError, load_model_presets


def test_reads_named_presets_and_ignores_global_defaults(tmp_path):
    config = tmp_path / "models.ini"
    config.write_text("""[*]
n-gpu-layers = 99
[qwen4]
model = /models/qwen4-00001-of-00002.gguf
ctx-size = 65536
chat-template-kwargs = {"reasoning_effort":"low"}
[minicpm5]
model = /models/minicpm5.gguf
ctx-size = 65536
""")

    presets = load_model_presets(config)

    assert [preset.preset_id for preset in presets] == ["qwen4", "minicpm5"]
    assert presets[0].context_size == 65536
    assert presets[0].display_name == "qwen4"
    assert presets[1].model_path.name == "minicpm5.gguf"


def test_applies_optional_presentation_metadata_without_changing_preset(tmp_path):
    config = tmp_path / "models.ini"
    config.write_text("[minicpm5]\nmodel = /models/MiniCPM5.gguf\nctx-size = 65536\n")
    metadata = tmp_path / "models.json"
    metadata.write_text(json.dumps({
        "minicpm5": {"name": "MiniCPM5", "role": "Hermes default", "recommended": True}
    }))

    preset, = load_model_presets(config, metadata)

    assert preset.display_name == "MiniCPM5"
    assert preset.role == "Hermes default"
    assert preset.recommended is True
    assert preset.context_size == 65536


@pytest.mark.parametrize("body", [
    "[broken]\nmodel = /models/a.gguf\n",
    "[missing-context]\nmodel = /models/a.gguf\n",
    "[bad-context]\nmodel = /models/a.gguf\nctx-size = many\n",
    "[zero-context]\nmodel = /models/a.gguf\nctx-size = 0\n",
])
def test_rejects_invalid_preset(body, tmp_path):
    config = tmp_path / "models.ini"
    config.write_text(body)
    with pytest.raises(ModelConfigError):
        load_model_presets(config)


def test_rejects_invalid_metadata(tmp_path):
    config = tmp_path / "models.ini"
    config.write_text("[a]\nmodel = /models/a.gguf\nctx-size = 1024\n")
    metadata = tmp_path / "models.json"
    metadata.write_text("[]")

    with pytest.raises(ModelConfigError, match="JSON object"):
        load_model_presets(config, metadata)


def test_removes_split_gguf_shard_suffix_from_display_name(tmp_path):
    config = tmp_path / "models.ini"
    config.write_text("""[qwen4]
model = /models/Qwen4-35B-A3B-00001-of-00002.gguf
ctx-size = 65536
""")

    preset, = load_model_presets(config)

    assert preset.display_name == "Qwen4 35B A3B"

def test_loads_the_current_bc250_preset_layout(tmp_path):
    config = tmp_path / "bc250-models.ini"
    config.write_text("""[*]
n-gpu-layers = 99
flash-attn = on
cache-type-k = q8_0
cache-type-v = q8_0
cache-ram = 0
ctx-checkpoints = 0
parallel = 1
spec-type = none

[qwen4]
model = /home/test/Models/Qwen4-35B-A3B/Qwen4-35B-A3B-UD-IQ2_XXS-00001-of-00002.gguf
ctx-size = 65536
lazy-mode = on
chat-template-kwargs = {"reasoning_effort":"low"}

[qwen35-heretic]
model = /home/test/Models/Qwen3.5-9B-heretic-Q8_0.gguf
ctx-size = 16384

[minicpm5]
model = /home/test/Models/MiniCPM5-15B-A2.5B/MiniCPM5-15B-A2.5B-Q4_K_M.gguf
ctx-size = 65536
jinja = true

[nanbeige43]
model = /home/test/Models/Nanbeige4.3-3B/Nanbeige4.3-3B-Q6_K.gguf
ctx-size = 16384
""")

    presets = load_model_presets(config)

    assert [preset.preset_id for preset in presets] == [
        "qwen4", "qwen35-heretic", "minicpm5", "nanbeige43"
    ]
    assert presets[0].display_name == "Qwen4 35B A3B Qwen4 35B A3B UD IQ2 XXS"
    assert presets[2].context_size == 65536
