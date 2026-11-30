from dataclasses import dataclass
from typing import Any

from bigquery.scripts.dataset_config import (
    validate_dataset_config,
)

from bigquery.scripts.config_consistency import (
    validate_config_consistency,
)


@dataclass(frozen=True)
class DatasetDefinition:
    dataset_id: str
    project_id: str
    location: str
    layer: str
    ddl: str


@dataclass(frozen=True)
class DatasetPlan:
    project_id: str
    location: str
    datasets: tuple[DatasetDefinition, ...]

    @property
    def total_datasets(self) -> int:
        return len(self.datasets)

def sql_string(value: str) -> str:
    """Escape a GoogleSQL single-quoted string."""

    escaped = (
        value
        .replace("\\", "\\\\")
        .replace("'", "\\'")
        .replace("\n", "\\n")
        .replace("\r", "\\r")
        .replace("\t", "\\t")
    )

    return f"'{escaped}'"


def build_dataset_ddl(
    config: dict[str, Any],
    dataset_id: str,
) -> str:
    """Generate CREATE SCHEMA DDL for one dataset."""

    validate_dataset_config(config)

    project_id = config["project"]["project_id"]
    location = config["project"]["location"]

    dataset = config["datasets"][dataset_id]

    options = [
        f"location = {sql_string(location)}",
        (
            "description = "
            f"{sql_string(dataset['description'])}"
        ),
    ]

    expiration = dataset.get(
        "default_table_expiration_days"
    )

    if expiration is not None:

        options.append(
            f"default_table_expiration_days = {expiration}"
        )

    labels = dataset.get("labels", {})

    if labels:

        label_entries = [
            f"({sql_string(key)}, {sql_string(value)})"
            for key, value in sorted(labels.items())
        ]

        label_sql = ",\n        ".join(label_entries)

        options.append(
            f"labels = [\n"
            f"        {label_sql}\n"
            f"    ]"
        )

    options_sql = ",\n    ".join(options)

    return (
        f"CREATE SCHEMA IF NOT EXISTS "
        f"`{project_id}.{dataset_id}`\n"
        f"OPTIONS (\n"
        f"    {options_sql}\n"
        f");\n"
    )


def build_dataset_plan(
    config: dict[str, Any],
    iam_config: dict[str, Any],
) -> DatasetPlan:
    """Generate a validated dataset deployment plan."""

    validate_config_consistency(
        config,
        iam_config,
    )

    project_id = config["project"]["project_id"]
    location = config["project"]["location"]

    definitions = []

    for dataset_id, dataset in config["datasets"].items():

        if not dataset["enabled"]:
            continue

        definition = DatasetDefinition(
            dataset_id=dataset_id,
            project_id=project_id,
            location=location,
            layer=dataset["layer"],
            ddl=build_dataset_ddl(
                config,
                dataset_id,
            ),
        )

        definitions.append(definition)

    return DatasetPlan(
        project_id=project_id,
        location=location,
        datasets=tuple(definitions),
    )