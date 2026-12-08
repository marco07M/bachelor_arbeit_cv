"""Dedicated entry point, independent of private example files and real credentials."""

import importlib.util
import sys
import zipfile
from pathlib import Path

import pytest

from participant_api.cli import main


def test_help_does_not_read_configuration_or_contact_service(monkeypatch, capsys):
    def forbidden(*args, **kwargs):
        pytest.fail("Help must not load credentials or contact a server")

    monkeypatch.setattr("participant_api.cli.load_config", forbidden)
    assert main(["--help"]) == 0
    assert "Firmen-PC" in capsys.readouterr().out


def test_company_environment_does_not_need_gpu_packages():
    # This is a genuinely separate uv environment installed without the models extra.
    assert importlib.util.find_spec("torch") is None
    assert importlib.util.find_spec("transformers") is None
    assert not {"torch", "transformers"} & set(sys.modules)


def test_default_config_uses_main_sequence_without_ocr():
    from participant_api.cli import DEFAULT_CONFIG
    from participant_api.config import connection_config, load_config

    config = load_config(DEFAULT_CONFIG)
    local_config = load_config(Path("../configs/vlm-comparison.yaml"))
    assert config.methods == local_config.methods == ["vlm"]
    assert config.pdf.model_dump() == local_config.pdf.model_dump()
    assert config.signature.model_dump(exclude={"backend"}) == local_config.signature.model_dump(
        exclude={"backend"}
    )
    assert config.signature.backend == "vlm"
    assert local_config.signature.backend == "local_vlm"
    assert config.models["vlm"].max_pixels == local_config.models["vlm"].max_pixels
    assert config.models["vlm"].max_new_tokens == 32768
    assert config.models["vlm"].max_new_tokens >= local_config.models["vlm"].max_new_tokens
    api_options = connection_config(config.models["vlm"])
    assert api_options.timeout_seconds == 300
    assert api_options.reasoning_effort == "low"
    assert api_options.model_env == "BMW_VLM_MODEL"
    for model in config.models.values():
        options = connection_config(model)
        assert options.auth == "oauth2" and options.token_auth_method == "basic"
        assert options.api_key_header == "x-apikey"
        assert options.client_id_env == "BMW_AI_CLIENT_ID"


def test_export_contains_shared_sources_but_no_private_data(tmp_path):
    script = Path(__file__).resolve().parents[1] / "scripts" / "export_company_bundle.py"
    spec = importlib.util.spec_from_file_location("company_bundle", script)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    output = module.build_bundle(tmp_path / "company.zip")
    with zipfile.ZipFile(output) as archive:
        names = set(archive.namelist())
    assert "software/api_firmen_pc/main.py" in names
    assert "software/verarbeitung/src/participant_bench/runner.py" in names
    assert "software/verarbeitung/src/participant_bench/vlm_cells.py" in names
    assert "software/verarbeitung/src/participant_bench/person_roles.py" in names
    assert "software/verarbeitung/src/participant_bench/document_names.py" in names
    assert "software/verarbeitung/src/participant_bench/roster_benchmark/detail_report.py" in names
    assert "software/verarbeitung/src/participant_bench/roster_benchmark/assignment_report.py" in names
    assert "software/api_firmen_pc/start_api_testframework.cmd" in names
    assert "software/api_firmen_pc/testframework/main.py" in names
    assert "software/api_firmen_pc/testframework/config.yaml" in names
    assert "software/testframework/config.yaml" in names
    assert "software/api_firmen_pc/testframework/referenz/README.md" in names
    assert "software/api_firmen_pc/uv.lock" in names
    assert "software/api_firmen_pc/certificates/BMW_Trusted_Certificates_Latest.pem" in names
    assert "software/api_firmen_pc/docs/gate-zugang.md" in names
    assert "software/configs/vlm-comparison.yaml" in names
    assert "software/configs/benchmark-8b.yaml" in names
    assert "software/verarbeitung/src/participant_bench/field_signals.py" in names
    assert "software/verarbeitung/src/participant_bench/crop_reread.py" in names
    assert "software/verarbeitung/src/participant_bench/document_export.py" in names
    assert "software/verarbeitung/src/participant_bench/roster_benchmark/duplicate_review.py" in names
    assert "software/verarbeitung/src/participant_bench/roster_benchmark/schriftart_report.py" in names
    assert "software/verarbeitung/src/participant_bench/roster_benchmark/scientific_validity.py" in names
    assert not any(
        name.endswith(".pdf") or {"privat", ".venv", "models", "runs", ".cache"} & set(Path(name).parts)
        for name in names
    )
    with pytest.raises(FileExistsError):
        module.build_bundle(output)


def test_api_framework_uses_api_vlm_and_same_matching_settings_as_local():
    from participant_bench.roster_benchmark.config import load_config as load_benchmark

    from participant_api.benchmark import DEFAULT_CONFIG
    from participant_api.config import load_config

    config = load_benchmark(DEFAULT_CONFIG)
    local = load_benchmark(Path("../testframework/config.yaml"))
    assert config.matching == local.matching and config.reference == local.reference
    extraction = load_config(DEFAULT_CONFIG.parent / config.extraction_config)
    assert extraction.methods == ["vlm"] and not extraction.pdf.auto_orient
    assert extraction.models["vlm"].backend == "api"
    assert not config.signature_detail_checks


def test_api_ocr_profile_has_separate_configured_remote_llm_and_vlm():
    from participant_api.config import connection_config, load_config

    config = load_config(Path("configs/api-ocr.yaml"))
    assert config.models["ocr_llm"].backend == config.models["vlm"].backend == "api"
    assert connection_config(config.models["ocr_llm"]).model_env == "BMW_LLM_MODEL"
    assert connection_config(config.models["vlm"]).model_env == "BMW_VLM_MODEL"


def test_api_profiles_match_local_8b_vlm_parameters_and_header_aliases():
    from participant_api.cli import DEFAULT_CONFIG
    from participant_api.config import connection_config, load_config

    api_bmw = load_config(DEFAULT_CONFIG)
    api_generic = load_config(Path("configs/api.yaml"))
    local_8b = load_config(Path("../configs/benchmark-8b.yaml"))

    assert api_bmw.pdf.dpi == api_generic.pdf.dpi == local_8b.pdf.dpi == 220
    assert api_bmw.rules.header_aliases == api_generic.rules.header_aliases == local_8b.rules.header_aliases
    assert "geburtstag" in api_bmw.rules.header_aliases["date"]
    assert "geburtsdatum" in api_bmw.rules.header_aliases["date"]

    for cfg in (api_bmw, api_generic):
        vlm = cfg.models["vlm"]
        ref = local_8b.models["vlm"]
        assert vlm.max_new_tokens == 32768
        assert ref.max_new_tokens == 8192
        assert vlm.min_pixels == ref.min_pixels == 65536
        assert vlm.max_pixels == ref.max_pixels == 1048576
        assert vlm.tile_height is ref.tile_height is None
        assert vlm.tile_overlap == ref.tile_overlap == 0
        assert vlm.do_sample is ref.do_sample is False
        assert vlm.reread_uncertain_crops is ref.reread_uncertain_crops is False
    assert connection_config(api_bmw.models["vlm"]).reasoning_effort == "low"
    assert connection_config(api_generic.models["vlm"]).reasoning_effort is None
    assert api_generic.models["ocr_llm"].max_new_tokens == 32768


def test_api_benchmark_cli_forwards_single_file_selection(tmp_path, monkeypatch):
    from participant_bench.roster_benchmark import cli as benchmark_cli

    from participant_api.benchmark import main as api_benchmark_main

    cfg = tmp_path / "bench.yaml"
    cfg.write_text("{}", encoding="utf-8")
    calls = []
    monkeypatch.setattr(benchmark_cli, "run_benchmark", lambda *a, **kw: calls.append(kw) or (tmp_path, {}))
    assert api_benchmark_main(["run", "--config", str(cfg), "--prompt-documents", "--file", "140830"]) == 0
    assert calls[0]["files"] == ["140830"]
    assert calls[0]["allow_api"] is True
    assert "prompt_documents" not in calls[0]
