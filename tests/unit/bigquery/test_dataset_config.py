import pytest

from bigquery.scripts.dataset_config import (
    DatasetConfigurationError,
    load_dataset_config,
    validate_dataset_config,
)


@pytest.fixture
def config(monkeypatch):

    monkeypatch.setenv(
        "GCP_PROJECT_ID",
        "airline-local-demo",
    )

    return load_dataset_config(
        "config/bigquery.yaml"
    )


def test_valid_configuration(config):

    validate_dataset_config(config)


def test_project_id_resolution(config):

    assert config["project"]["project_id"] == (
        "airline-local-demo"
    )


def test_dataset_count(config):

    assert len(config["datasets"]) == 3


def test_dataset_location(config):

    assert config["project"]["location"] == "asia-south1"


def test_missing_environment_variable(monkeypatch):

    monkeypatch.delenv(
        "GCP_PROJECT_ID",
        raising=False,
    )

    with pytest.raises(
        DatasetConfigurationError,
        match="Missing environment variable",
    ):
        load_dataset_config("config/bigquery.yaml")


def test_missing_required_section(config):

    del config["datasets"]

    with pytest.raises(
        DatasetConfigurationError,
        match="Missing required sections",
    ):
        validate_dataset_config(config)


def test_invalid_project_id(config):

    config["project"]["project_id"] = "Invalid_Project"

    with pytest.raises(
        DatasetConfigurationError,
        match="Invalid project ID",
    ):
        validate_dataset_config(config)


def test_invalid_location(config):

    config["project"]["location"] = "US"

    with pytest.raises(
        DatasetConfigurationError,
        match="Unsupported project location",
    ):
        validate_dataset_config(config)


def test_invalid_dataset_id(config):

    config["datasets"]["invalid-dataset"] = (
        config["datasets"].pop("airline_staging")
    )

    with pytest.raises(
        DatasetConfigurationError,
        match="Invalid dataset ID",
    ):
        validate_dataset_config(config)


def test_invalid_dataset_layer(config):

    config["datasets"]["airline_staging"][
        "layer"
    ] = "unknown"

    with pytest.raises(
        DatasetConfigurationError,
        match="Invalid dataset layer",
    ):
        validate_dataset_config(config)


@pytest.mark.parametrize(
    "expiration",
    [-1, 0, "30", True],
)
def test_invalid_expiration(config, expiration):

    config["datasets"]["airline_staging"][
        "default_table_expiration_days"
    ] = expiration

    with pytest.raises(
        DatasetConfigurationError,
        match="Invalid table expiration",
    ):
        validate_dataset_config(config)


def test_valid_expiration(config):

    config["datasets"]["airline_staging"][
        "default_table_expiration_days"
    ] = 30

    validate_dataset_config(config)


def test_invalid_label_key(config):

    config["datasets"]["airline_staging"][
        "labels"
    ]["InvalidKey"] = "value"

    with pytest.raises(
        DatasetConfigurationError,
        match="Invalid label key",
    ):
        validate_dataset_config(config)


def test_invalid_label_value(config):

    config["datasets"]["airline_staging"][
        "labels"
    ]["domain"] = "Invalid Value"

    with pytest.raises(
        DatasetConfigurationError,
        match="Invalid label value",
    ):
        validate_dataset_config(config)


def test_layer_label_mismatch(config):

    config["datasets"]["airline_staging"][
        "labels"
    ]["layer"] = "warehouse"

    with pytest.raises(
        DatasetConfigurationError,
        match="Layer label mismatch",
    ):
        validate_dataset_config(config)


def test_environment_label_mismatch(config):

    config["datasets"]["airline_staging"][
        "labels"
    ]["environment"] = "prod"

    with pytest.raises(
        DatasetConfigurationError,
        match="Environment label mismatch",
    ):
        validate_dataset_config(config)


def test_dry_run_cannot_be_disabled(config):

    config["security"]["dry_run"] = False

    with pytest.raises(
        DatasetConfigurationError,
        match="Only dry-run mode is supported",
    ):
        validate_dataset_config(config)


def test_invalid_environment(config):

    config["environment"] = "unknown"

    with pytest.raises(
        DatasetConfigurationError,
        match="Invalid environment",
    ):
        validate_dataset_config(config)


def test_empty_datasets(config):

    config["datasets"] = {}

    with pytest.raises(
        DatasetConfigurationError,
        match="At least one dataset",
    ):
        validate_dataset_config(config)