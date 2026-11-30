import pytest

from bigquery.scripts.dataset_config import (
    DatasetConfigurationError,
    load_dataset_config,
)

from bigquery.scripts.config_consistency import (
    validate_config_consistency,
)

from infrastructure.iam.config_validator import (
    load_iam_config,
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


def test_valid_config_consistency(configs):

    config, iam_config = configs

    validate_config_consistency(
        config,
        iam_config,
    )


def test_project_mismatch(configs):

    config, iam_config = configs

    config["project"]["project_id"] = (
        "another-airline-project"
    )

    with pytest.raises(
        DatasetConfigurationError,
        match="Project ID mismatch",
    ):
        validate_config_consistency(
            config,
            iam_config,
        )


def test_location_mismatch(configs):

    config, iam_config = configs

    iam_config["project"]["region"] = "us-central1"

    with pytest.raises(
        DatasetConfigurationError,
        match="Location mismatch",
    ):
        validate_config_consistency(
            config,
            iam_config,
        )


def test_missing_iam_dataset(configs):

    config, iam_config = configs

    del iam_config["bigquery"]["datasets"][
        "airline_staging"
    ]

    with pytest.raises(
        DatasetConfigurationError,
        match="Missing IAM configuration",
    ):
        validate_config_consistency(
            config,
            iam_config,
        )


def test_unexpected_iam_dataset(configs):

    config, iam_config = configs

    del config["datasets"]["airline_analytics"]

    with pytest.raises(
        DatasetConfigurationError,
        match="IAM references undefined",
    ):
        validate_config_consistency(
            config,
            iam_config,
        )


def test_disabled_dataset_with_iam_binding(configs):

    config, iam_config = configs

    config["datasets"]["airline_analytics"][
        "enabled"
    ] = False

    with pytest.raises(
        DatasetConfigurationError,
        match="IAM references undefined or disabled",
    ):
        validate_config_consistency(
            config,
            iam_config,
        )


def test_missing_data_editor_binding(configs):

    config, iam_config = configs

    iam_config["bigquery"]["datasets"][
        "airline_warehouse"
    ]["bindings"][0]["role"] = (
        "roles/bigquery.dataViewer"
    )

    with pytest.raises(
        DatasetConfigurationError,
        match="Missing BigQuery Data Editor",
    ):
        validate_config_consistency(
            config,
            iam_config,
        )