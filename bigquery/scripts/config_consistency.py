from typing import Any

from bigquery.scripts.dataset_config import (
    DatasetConfigurationError,
    validate_dataset_config,
)

from infrastructure.iam.config_validator import (
    validate_iam_config,
)


def validate_config_consistency(
    dataset_config: dict[str, Any],
    iam_config: dict[str, Any],
) -> None:
    """Validate consistency between BigQuery and IAM."""

    validate_dataset_config(dataset_config)
    validate_iam_config(iam_config)

    dataset_project = dataset_config["project"]
    iam_project = iam_config["project"]

    # Validate project consistency
    if (
        dataset_project["project_id"]
        != iam_project["project_id"]
    ):
        raise DatasetConfigurationError(
            "Project ID mismatch between BigQuery and IAM"
        )

    # Validate regional consistency
    if (
        dataset_project["location"]
        != iam_project["region"]
    ):
        raise DatasetConfigurationError(
            "Location mismatch between BigQuery and IAM"
        )

    # Identify enabled BigQuery datasets
    enabled_datasets = {
        dataset_id
        for dataset_id, dataset
        in dataset_config["datasets"].items()
        if dataset["enabled"]
    }

    # Identify datasets configured in IAM
    iam_datasets = set(
        iam_config["bigquery"]["datasets"]
    )

    missing_iam = enabled_datasets - iam_datasets

    if missing_iam:
        raise DatasetConfigurationError(
            f"Missing IAM configuration for datasets: "
            f"{sorted(missing_iam)}"
        )

    unexpected_iam = iam_datasets - enabled_datasets

    if unexpected_iam:
        raise DatasetConfigurationError(
            f"IAM references undefined or disabled datasets: "
            f"{sorted(unexpected_iam)}"
        )

    # Validate required workload access
    for dataset_id in enabled_datasets:

        bindings = iam_config["bigquery"]["datasets"][
            dataset_id
        ]["bindings"]

        has_editor_access = any(
            binding["service_account"] == "bigquery"
            and binding["role"] == "roles/bigquery.dataEditor"
            for binding in bindings
        )

        if not has_editor_access:
            raise DatasetConfigurationError(
                f"Missing BigQuery Data Editor binding: "
                f"{dataset_id}"
            )