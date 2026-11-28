import pytest

from infrastructure.iam.config_validator import (
    IAMConfigurationError,
    load_iam_config,
)

from infrastructure.iam.command_builder import (
    get_service_account_email,
    build_service_account_commands,
    build_project_iam_commands,
    build_storage_iam_commands,
    build_bigquery_grant_statements,
    build_iam_plan,
)


@pytest.fixture
def config(monkeypatch):

    monkeypatch.setenv(
        "GCP_PROJECT_ID",
        "airline-local-demo",
    )

    return load_iam_config("config/iam.yaml")


def test_service_account_email():

    email = get_service_account_email(
        "airline-local-demo",
        "airline-bigquery-sa",
    )

    assert email == (
        "airline-bigquery-sa@"
        "airline-local-demo.iam.gserviceaccount.com"
    )


def test_service_account_command_count(config):

    commands = build_service_account_commands(config)

    assert len(commands) == 2


def test_disabled_account_is_skipped(config):

    commands = build_service_account_commands(config)

    assert all(
        "airline-composer-sa" not in command
        for command in commands
    )


def test_service_account_creation_command(config):

    commands = build_service_account_commands(config)

    assert commands[0][:5] == (
        "gcloud",
        "iam",
        "service-accounts",
        "create",
        "airline-dataproc-sa",
    )


def test_project_iam_command_count(config):

    commands = build_project_iam_commands(config)

    assert len(commands) == 2


def test_bigquery_job_user_role(config):

    commands = build_project_iam_commands(config)

    assert any(
        "--role=roles/bigquery.jobUser" in command
        for command in commands
    )


def test_dataproc_worker_role(config):

    commands = build_project_iam_commands(config)

    assert any(
        "--role=roles/dataproc.worker" in command
        for command in commands
    )


def test_storage_command_count(config):

    commands = build_storage_iam_commands(config)

    assert len(commands) == 5


def test_curated_bucket_read_access(config):

    commands = build_storage_iam_commands(config)

    assert any(
        "gs://airline-local-demo-airline-curated"
        in command
        and "--role=roles/storage.objectViewer"
        in command
        and (
            "--member=serviceAccount:"
            "airline-bigquery-sa@"
            "airline-local-demo.iam.gserviceaccount.com"
        ) in command
        for command in commands
    )


def test_bigquery_cannot_access_raw_bucket(config):

    commands = build_storage_iam_commands(config)

    raw_commands = [
        command
        for command in commands
        if "gs://airline-local-demo-airline-raw"
        in command
    ]

    assert raw_commands

    assert all(
        "airline-bigquery-sa" not in " ".join(command)
        for command in raw_commands
    )


def test_bigquery_grant_count(config):

    statements = build_bigquery_grant_statements(config)

    assert len(statements) == 3


@pytest.mark.parametrize(
    "dataset",
    [
        "airline_staging",
        "airline_warehouse",
        "airline_analytics",
    ],
)
def test_bigquery_dataset_grant(config, dataset):

    statements = build_bigquery_grant_statements(config)

    expected = (
        "GRANT `roles/bigquery.dataEditor`\n"
        f"ON SCHEMA `airline-local-demo.{dataset}`\n"
        'TO "serviceAccount:airline-bigquery-sa@'
        'airline-local-demo.iam.gserviceaccount.com";'
    )

    assert expected in statements


def test_complete_iam_plan(config):

    plan = build_iam_plan(config)

    assert plan.total_operations == 12


def test_invalid_configuration_rejected(config):

    config["security"]["dry_run"] = False

    with pytest.raises(
        IAMConfigurationError,
        match="Only dry-run mode is supported",
    ):
        build_iam_plan(config)


def test_deterministic_plan_generation(config):

    first_plan = build_iam_plan(config)

    second_plan = build_iam_plan(config)

    assert first_plan == second_plan


def test_no_service_account_key_commands(config):

    plan = build_iam_plan(config)

    commands = (
        plan.service_account_commands
        + plan.project_iam_commands
        + plan.storage_iam_commands
    )

    assert all(
        "keys" not in command
        for command in commands
    )


def test_command_builder_does_not_execute_processes(
    config,
    monkeypatch,
):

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

    plan = build_iam_plan(config)

    assert plan.total_operations == 12