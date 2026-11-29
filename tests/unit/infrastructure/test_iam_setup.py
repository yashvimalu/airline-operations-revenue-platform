import json

import pytest

from infrastructure.iam.config_validator import (
    load_iam_config,
)

from infrastructure.iam.command_builder import (
    build_iam_plan,
)

from infrastructure.iam.setup_iam import (
    quote_powershell_argument,
    format_powershell_command,
    render_powershell_script,
    render_bigquery_script,
    render_manifest,
    write_deployment_artifacts,
    parse_arguments,
    main,
)


@pytest.fixture
def plan(monkeypatch):

    monkeypatch.setenv(
        "GCP_PROJECT_ID",
        "airline-local-demo",
    )

    config = load_iam_config("config/iam.yaml")

    return build_iam_plan(config)


def test_powershell_argument_escaping():

    assert (
        quote_powershell_argument("Airline's account")
        == "'Airline''s account'"
    )


def test_format_powershell_command():

    command = ("gcloud", "projects", "list")

    assert format_powershell_command(command) == (
        "& 'gcloud' 'projects' 'list'"
    )


def test_powershell_preview_guard(plan):

    script = render_powershell_script(
        plan.service_account_commands,
        "Test deployment",
    )

    assert "param([switch]$Execute)" in script
    assert "if (-not $Execute)" in script
    assert "PREVIEW MODE" in script
    assert "return" in script


def test_powershell_exit_code_check(plan):

    script = render_powershell_script(
        plan.project_iam_commands,
        "Test deployment",
    )

    assert "$LASTEXITCODE -ne 0" in script


def test_bigquery_script_generation(plan):

    script = render_bigquery_script(
        plan.bigquery_grant_statements
    )

    assert script.count("ON SCHEMA") == 3
    assert "CLOUD REFERENCE ONLY" in script


def test_manifest_generation(plan):

    manifest = json.loads(
        render_manifest(plan)
    )

    assert manifest["mode"] == "preview"
    assert manifest["cloud_operations_executed"] == 0
    assert manifest["total_planned_operations"] == 12


def test_manifest_operation_counts(plan):

    manifest = json.loads(
        render_manifest(plan)
    )

    assert manifest["operation_counts"] == {
        "service_accounts": 2,
        "project_iam": 2,
        "storage_iam": 5,
        "bigquery_grants": 3,
    }


def test_artifact_generation(plan, tmp_path):

    files = write_deployment_artifacts(
        plan,
        tmp_path,
    )

    assert len(files) == 5
    assert all(path.is_file() for path in files)


def test_expected_artifact_names(plan, tmp_path):

    files = write_deployment_artifacts(
        plan,
        tmp_path,
    )

    assert {path.name for path in files} == {
        "01_create_service_accounts.ps1",
        "02_grant_project_roles.ps1",
        "03_grant_storage_roles.ps1",
        "04_grant_dataset_permissions.sql",
        "iam_plan.json",
    }


def test_repeated_artifact_generation(plan, tmp_path):

    files = write_deployment_artifacts(
        plan,
        tmp_path,
    )

    first_contents = {
        path.name: path.read_bytes()
        for path in files
    }

    files = write_deployment_artifacts(
        plan,
        tmp_path,
    )

    second_contents = {
        path.name: path.read_bytes()
        for path in files
    }

    assert first_contents == second_contents


def test_default_cli_arguments():

    args = parse_arguments([])

    assert args.config.as_posix() == "config/iam.yaml"
    assert args.output_dir.as_posix() == "dist/iam"


def test_cli_success(monkeypatch, tmp_path):

    monkeypatch.setenv(
        "GCP_PROJECT_ID",
        "airline-local-demo",
    )

    exit_code = main([
        "--config",
        "config/iam.yaml",
        "--output-dir",
        str(tmp_path),
    ])

    assert exit_code == 0
    assert (tmp_path / "iam_plan.json").exists()


def test_cli_invalid_config(tmp_path):

    exit_code = main([
        "--config",
        str(tmp_path / "missing.yaml"),
        "--output-dir",
        str(tmp_path / "output"),
    ])

    assert exit_code == 1
    assert not (tmp_path / "output").exists()


def test_cli_missing_environment_variable(
    monkeypatch,
    tmp_path,
):

    monkeypatch.delenv(
        "GCP_PROJECT_ID",
        raising=False,
    )

    exit_code = main([
        "--config",
        "config/iam.yaml",
        "--output-dir",
        str(tmp_path),
    ])

    assert exit_code == 1
    assert not (tmp_path / "iam_plan.json").exists()


def test_cli_does_not_execute_processes(
    monkeypatch,
    tmp_path,
):

    monkeypatch.setenv(
        "GCP_PROJECT_ID",
        "airline-local-demo",
    )

    def reject_execution(*args, **kwargs):
        pytest.fail("External process execution attempted")

    monkeypatch.setattr(
        "subprocess.Popen",
        reject_execution,
    )

    monkeypatch.setattr(
        "os.system",
        reject_execution,
    )

    exit_code = main([
        "--output-dir",
        str(tmp_path),
    ])

    assert exit_code == 0