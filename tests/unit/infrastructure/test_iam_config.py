import pytest

from infrastructure.iam.config_validator import (
    IAMConfigurationError,
    load_iam_config,
    validate_iam_config,
)


@pytest.fixture
def valid_config(monkeypatch):

    monkeypatch.setenv(
        "GCP_PROJECT_ID",
        "airline-local-demo",
    )

    return load_iam_config("config/iam.yaml")


def test_valid_configuration(valid_config):

    validate_iam_config(valid_config)


def test_environment_variable_resolution(valid_config):

    assert (
        valid_config["project"]["project_id"]
        == "airline-local-demo"
    )


def test_bucket_name_resolution(valid_config):

    assert (
        valid_config["storage"]["buckets"]["curated"]["name"]
        == "airline-local-demo-airline-curated"
    )


def test_missing_environment_variable(monkeypatch):

    monkeypatch.delenv(
        "GCP_PROJECT_ID",
        raising=False,
    )

    with pytest.raises(
        IAMConfigurationError,
        match="Missing environment variable",
    ):
        load_iam_config("config/iam.yaml")


def test_missing_required_section(valid_config):

    del valid_config["storage"]

    with pytest.raises(
        IAMConfigurationError,
        match="Missing required sections",
    ):
        validate_iam_config(valid_config)


def test_invalid_project_id(valid_config):

    valid_config["project"]["project_id"] = "Invalid_Project"

    with pytest.raises(
        IAMConfigurationError,
        match="Invalid GCP project ID",
    ):
        validate_iam_config(valid_config)


@pytest.mark.parametrize(
    "role",
    [
        "roles/owner",
        "roles/editor",
        "roles/viewer",
    ],
)
def test_forbidden_roles(valid_config, role):

    valid_config["service_accounts"]["bigquery"][
        "project_roles"
    ].append(role)

    with pytest.raises(
        IAMConfigurationError,
        match="Forbidden IAM role",
    ):
        validate_iam_config(valid_config)


def test_unsupported_role(valid_config):

    valid_config["service_accounts"]["bigquery"][
        "project_roles"
    ].append("roles/bigquery.admin")

    with pytest.raises(
        IAMConfigurationError,
        match="Unsupported IAM role",
    ):
        validate_iam_config(valid_config)


def test_duplicate_service_account(valid_config):

    valid_config["service_accounts"]["bigquery"][
        "account_id"
    ] = "airline-dataproc-sa"

    with pytest.raises(
        IAMConfigurationError,
        match="Duplicate service account ID",
    ):
        validate_iam_config(valid_config)


def test_unknown_service_account(valid_config):

    valid_config["storage"]["buckets"]["curated"][
        "bindings"
    ].append({
        "service_account": "unknown",
        "role": "roles/storage.objectViewer",
    })

    with pytest.raises(
        IAMConfigurationError,
        match="Unknown service account",
    ):
        validate_iam_config(valid_config)


def test_disabled_service_account_binding(valid_config):

    valid_config["storage"]["buckets"]["curated"][
        "bindings"
    ].append({
        "service_account": "composer",
        "role": "roles/storage.objectViewer",
    })

    with pytest.raises(
        IAMConfigurationError,
        match="Disabled service account",
    ):
        validate_iam_config(valid_config)


def test_dry_run_cannot_be_disabled(valid_config):

    valid_config["security"]["dry_run"] = False

    with pytest.raises(
        IAMConfigurationError,
        match="Only dry-run mode is supported",
    ):
        validate_iam_config(valid_config)


def test_service_account_keys_prohibited(valid_config):

    valid_config["security"][
        "allow_service_account_keys"
    ] = True

    with pytest.raises(
        IAMConfigurationError,
        match="Service account keys must remain disabled",
    ):
        validate_iam_config(valid_config)


def test_duplicate_binding(valid_config):

    bindings = valid_config["storage"]["buckets"][
        "curated"
    ]["bindings"]

    bindings.append(bindings[0].copy())

    with pytest.raises(
        IAMConfigurationError,
        match="Duplicate IAM binding",
    ):
        validate_iam_config(valid_config)


def test_invalid_dataset_role(valid_config):

    valid_config["bigquery"]["datasets"][
        "airline_staging"
    ]["bindings"][0]["role"] = "roles/storage.objectViewer"

    with pytest.raises(
        IAMConfigurationError,
        match="Unsupported IAM role",
    ):
        validate_iam_config(valid_config)

@pytest.mark.parametrize(
    "field",
    ["display_name", "description"],
)
def test_missing_service_account_metadata(
    valid_config,
    field,
):

    del valid_config["service_accounts"]["bigquery"][field]

    with pytest.raises(
        IAMConfigurationError,
        match=f"Invalid {field}",
    ):
        validate_iam_config(valid_config)        