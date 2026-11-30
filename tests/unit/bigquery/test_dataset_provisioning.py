import json

import pytest

from bigquery.scripts.dataset_config import (
    load_dataset_config,
)

from infrastructure.iam.config_validator import (
    load_iam_config,
)

from bigquery.scripts.dataset_ddl import (
    sql_string,
    build_dataset_ddl,
    build_dataset_plan,
)

from bigquery.scripts.provision_datasets import (
    render_manifest,
    write_artifacts,
    parse_arguments,
    main,
)


@pytest.fixture
def configs(monkeypatch):

    monkeypatch.setenv(
        "GCP_PROJECT_ID",
        "airline-local-demo",
    )

    return (
        load_dataset_config("config/bigquery.yaml"),
        load_iam_config("config/iam.yaml"),
    )


@pytest.fixture
def plan(configs):

    return build_dataset_plan(*configs)


def test_sql_string_escaping():

    assert sql_string("Airline's data") == (
        "'Airline\\'s data'"
    )


def test_sql_backslash_escaping():

    assert sql_string("a\\b") == "'a\\\\b'"


def test_sql_newline_escaping():

    assert sql_string("a\nb") == "'a\\nb'"


@pytest.mark.parametrize(
    "dataset_id",
    [
        "airline_staging",
        "airline_warehouse",
        "airline_analytics",
    ],
)
def test_dataset_ddl(configs, dataset_id):

    config, _ = configs

    ddl = build_dataset_ddl(
        config,
        dataset_id,
    )

    assert "CREATE SCHEMA IF NOT EXISTS" in ddl

    assert (
        f"`airline-local-demo.{dataset_id}`"
        in ddl
    )

    assert "location = 'asia-south1'" in ddl


def test_dataset_labels(configs):

    config, _ = configs

    ddl = build_dataset_ddl(
        config,
        "airline_staging",
    )

    assert "('environment', 'dev')" in ddl
    assert "('domain', 'airline')" in ddl
    assert "('layer', 'staging')" in ddl


def test_default_expiration_omitted(configs):

    config, _ = configs

    ddl = build_dataset_ddl(
        config,
        "airline_staging",
    )

    assert "default_table_expiration_days" not in ddl


def test_configured_expiration(configs):

    config, _ = configs

    config["datasets"]["airline_staging"][
        "default_table_expiration_days"
    ] = 30

    ddl = build_dataset_ddl(
        config,
        "airline_staging",
    )

    assert "default_table_expiration_days = 30" in ddl


def test_dataset_plan_count(plan):

    assert plan.total_datasets == 3


def test_disabled_dataset_skipped(configs):

    config, iam_config = configs

    config["datasets"]["airline_analytics"][
        "enabled"
    ] = False

    del iam_config["bigquery"]["datasets"][
        "airline_analytics"
    ]

    plan = build_dataset_plan(
        config,
        iam_config,
    )

    assert plan.total_datasets == 2

    assert all(
        dataset.dataset_id != "airline_analytics"
        for dataset in plan.datasets
    )


def test_deterministic_plan(configs):

    first = build_dataset_plan(*configs)
    second = build_dataset_plan(*configs)

    assert first == second


def test_manifest(plan):

    manifest = json.loads(
        render_manifest(plan)
    )

    assert manifest["mode"] == "preview"
    assert manifest["total_datasets"] == 3
    assert manifest["cloud_operations_executed"] == 0


def test_artifact_generation(plan, tmp_path):

    files = write_artifacts(
        plan,
        tmp_path,
    )

    assert len(files) == 4

    assert all(
        path.is_file()
        for path in files
    )


def test_artifact_names(plan, tmp_path):

    files = write_artifacts(
        plan,
        tmp_path,
    )

    assert {path.name for path in files} == {
        "01_create_airline_staging_dataset.sql",
        "02_create_airline_warehouse_dataset.sql",
        "03_create_airline_analytics_dataset.sql",
        "dataset_manifest.json",
    }


def test_default_arguments():

    args = parse_arguments([])

    assert args.config.as_posix() == (
        "config/bigquery.yaml"
    )

    assert args.iam_config.as_posix() == (
        "config/iam.yaml"
    )

    assert args.output_dir.as_posix() == (
        "dist/bigquery"
    )


def test_cli_success(monkeypatch, tmp_path):

    monkeypatch.setenv(
        "GCP_PROJECT_ID",
        "airline-local-demo",
    )

    exit_code = main([
        "--output-dir",
        str(tmp_path),
    ])

    assert exit_code == 0

    assert (
        tmp_path / "dataset_manifest.json"
    ).exists()


def test_cli_invalid_config(tmp_path):

    exit_code = main([
        "--config",
        str(tmp_path / "missing.yaml"),
        "--output-dir",
        str(tmp_path / "output"),
    ])

    assert exit_code == 1

    assert not (
        tmp_path / "output"
    ).exists()


def test_cli_missing_environment_variable(
    monkeypatch,
    tmp_path,
):

    monkeypatch.delenv(
        "GCP_PROJECT_ID",
        raising=False,
    )

    exit_code = main([
        "--output-dir",
        str(tmp_path),
    ])

    assert exit_code == 1

    assert not (
        tmp_path / "dataset_manifest.json"
    ).exists()


def test_cli_does_not_execute_processes(
    monkeypatch,
    tmp_path,
):

    monkeypatch.setenv(
        "GCP_PROJECT_ID",
        "airline-local-demo",
    )

    def reject_execution(*args, **kwargs):

        pytest.fail(
            "External process execution attempted"
        )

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