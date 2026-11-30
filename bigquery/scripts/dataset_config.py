import re
from pathlib import Path
from typing import Any

import yaml

from infrastructure.iam.config_validator import (
    IAMConfigurationError,
    resolve_environment_variables,
)


class DatasetConfigurationError(ValueError):
    """Raised when BigQuery configuration is invalid."""


PROJECT_ID_PATTERN = re.compile(
    r"^[a-z][a-z0-9-]{4,28}[a-z0-9]$"
)

DATASET_ID_PATTERN = re.compile(
    r"^[A-Za-z0-9_]{1,1024}$"
)

LABEL_KEY_PATTERN = re.compile(
    r"^[a-z][a-z0-9_-]{0,62}$"
)

LABEL_VALUE_PATTERN = re.compile(
    r"^[a-z0-9_-]{0,63}$"
)

ALLOWED_LAYERS = {
    "staging",
    "warehouse",
    "analytics",
}

ALLOWED_ENVIRONMENTS = {
    "dev",
    "test",
    "prod",
}

def load_dataset_config(
    config_path: str | Path,
) -> dict[str, Any]:

    path = Path(config_path)

    if not path.is_file():
        raise DatasetConfigurationError(
            f"Configuration file not found: {path}"
        )

    try:
        with path.open("r", encoding="utf-8") as file:
            config = yaml.safe_load(file)

        config = resolve_environment_variables(config)

    except (
        OSError,
        yaml.YAMLError,
        IAMConfigurationError,
    ) as exc:

        raise DatasetConfigurationError(
            f"Unable to load configuration: {exc}"
        ) from exc

    validate_dataset_config(config)

    return config

def validate_labels(
    labels: Any,
    dataset_id: str,
) -> None:

    if not isinstance(labels, dict):
        raise DatasetConfigurationError(
            f"Labels must be a mapping: {dataset_id}"
        )

    if len(labels) > 64:
        raise DatasetConfigurationError(
            f"Too many labels: {dataset_id}"
        )

    for key, value in labels.items():

        if (
            not isinstance(key, str)
            or not LABEL_KEY_PATTERN.fullmatch(key)
        ):
            raise DatasetConfigurationError(
                f"Invalid label key: {key}"
            )

        if (
            not isinstance(value, str)
            or not LABEL_VALUE_PATTERN.fullmatch(value)
        ):
            raise DatasetConfigurationError(
                f"Invalid label value: {value}"
            )


def validate_dataset(
    dataset_id: str,
    dataset: Any,
    environment: str,
) -> None:

    if (
        not isinstance(dataset_id, str)
        or not DATASET_ID_PATTERN.fullmatch(dataset_id)
    ):
        raise DatasetConfigurationError(
            f"Invalid dataset ID: {dataset_id}"
        )

    if not isinstance(dataset, dict):
        raise DatasetConfigurationError(
            f"Invalid dataset definition: {dataset_id}"
        )

    description = dataset.get("description")

    if (
        not isinstance(description, str)
        or not description.strip()
        or len(description) > 16384
    ):
        raise DatasetConfigurationError(
            f"Invalid description: {dataset_id}"
        )

    layer = dataset.get("layer")

    if (
        not isinstance(layer, str)
        or layer not in ALLOWED_LAYERS
    ):
        raise DatasetConfigurationError(
            f"Invalid dataset layer: {layer}"
        )

    if not isinstance(dataset.get("enabled"), bool):
        raise DatasetConfigurationError(
            f"Invalid enabled flag: {dataset_id}"
        )

    expiration = dataset.get(
        "default_table_expiration_days"
    )

    if expiration is not None:

        if type(expiration) is not int or expiration <= 0:
            raise DatasetConfigurationError(
                f"Invalid table expiration: {dataset_id}"
            )

    labels = dataset.get("labels", {})

    validate_labels(labels, dataset_id)

    if labels.get("layer") != layer:
        raise DatasetConfigurationError(
            f"Layer label mismatch: {dataset_id}"
        )

    if labels.get("environment") != environment:
        raise DatasetConfigurationError(
            f"Environment label mismatch: {dataset_id}"
        )

def validate_dataset_config(
    config: Any,
) -> None:

    if not isinstance(config, dict):
        raise DatasetConfigurationError(
            "Configuration must be a mapping"
        )

    required_sections = {
        "version",
        "project",
        "environment",
        "security",
        "datasets",
    }

    missing = required_sections - config.keys()

    if missing:
        raise DatasetConfigurationError(
            f"Missing required sections: {sorted(missing)}"
        )

    if config["version"] != "1.0.0":
        raise DatasetConfigurationError(
            "Unsupported configuration version"
        )

    project = config["project"]

    if not isinstance(project, dict):
        raise DatasetConfigurationError(
            "Project must be a mapping"
        )

    project_id = project.get("project_id")

    if (
        not isinstance(project_id, str)
        or not PROJECT_ID_PATTERN.fullmatch(project_id)
    ):
        raise DatasetConfigurationError(
            f"Invalid project ID: {project_id}"
        )

    location = project.get("location")

    if location != "asia-south1":
        raise DatasetConfigurationError(
            f"Unsupported project location: {location}"
        )

    environment = config["environment"]

    if (
        not isinstance(environment, str)
        or environment not in ALLOWED_ENVIRONMENTS
    ):
        raise DatasetConfigurationError(
            f"Invalid environment: {environment}"
        )

    security = config["security"]

    if (
        not isinstance(security, dict)
        or security.get("dry_run") is not True
    ):
        raise DatasetConfigurationError(
            "Only dry-run mode is supported"
        )

    datasets = config["datasets"]

    if not isinstance(datasets, dict) or not datasets:
        raise DatasetConfigurationError(
            "At least one dataset is required"
        )

    for dataset_id, dataset in datasets.items():

        validate_dataset(
            dataset_id,
            dataset,
            environment,
        )            