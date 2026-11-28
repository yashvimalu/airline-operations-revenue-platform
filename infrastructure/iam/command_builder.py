from dataclasses import dataclass
from typing import Any

from infrastructure.iam.config_validator import (
    validate_iam_config,
)


@dataclass(frozen=True)
class IAMPlan:
    """Represents an offline IAM deployment plan."""

    service_account_commands: tuple[tuple[str, ...], ...]
    project_iam_commands: tuple[tuple[str, ...], ...]
    storage_iam_commands: tuple[tuple[str, ...], ...]
    bigquery_grant_statements: tuple[str, ...]

    @property
    def total_operations(self) -> int:
        return (
            len(self.service_account_commands)
            + len(self.project_iam_commands)
            + len(self.storage_iam_commands)
            + len(self.bigquery_grant_statements)
        )

def get_service_account_email(
    project_id: str,
    account_id: str,
) -> str:
    """Construct a GCP service account email address."""

    return (
        f"{account_id}@"
        f"{project_id}.iam.gserviceaccount.com"
    )

def build_service_account_commands(
    config: dict[str, Any],
) -> tuple[tuple[str, ...], ...]:
    """Generate commands for enabled service accounts."""

    project_id = config["project"]["project_id"]

    commands = []

    for account in config["service_accounts"].values():

        if not account["enabled"]:
            continue

        command = (
            "gcloud",
            "iam",
            "service-accounts",
            "create",
            account["account_id"],
            f"--project={project_id}",
            f"--display-name={account['display_name']}",
            f"--description={account['description']}",
        )

        commands.append(command)

    return tuple(commands)

def build_project_iam_commands(
    config: dict[str, Any],
) -> tuple[tuple[str, ...], ...]:
    """Generate project-level IAM role bindings."""

    project_id = config["project"]["project_id"]

    commands = []

    for account in config["service_accounts"].values():

        if not account["enabled"]:
            continue

        email = get_service_account_email(
            project_id,
            account["account_id"],
        )

        for role in account.get("project_roles", []):

            command = (
                "gcloud",
                "projects",
                "add-iam-policy-binding",
                project_id,
                f"--member=serviceAccount:{email}",
                f"--role={role}",
                "--condition=None",
            )

            commands.append(command)

    return tuple(commands)

def build_storage_iam_commands(
    config: dict[str, Any],
) -> tuple[tuple[str, ...], ...]:
    """Generate bucket-level IAM role bindings."""

    project_id = config["project"]["project_id"]

    accounts = config["service_accounts"]

    buckets = config["storage"]["buckets"]

    commands = []

    for bucket in buckets.values():

        bucket_uri = f"gs://{bucket['name']}"

        for binding in bucket.get("bindings", []):

            account = accounts[
                binding["service_account"]
            ]

            email = get_service_account_email(
                project_id,
                account["account_id"],
            )

            command = (
                "gcloud",
                "storage",
                "buckets",
                "add-iam-policy-binding",
                bucket_uri,
                f"--member=serviceAccount:{email}",
                f"--role={binding['role']}",
                "--condition=None",
            )

            commands.append(command)

    return tuple(commands)

def build_bigquery_grant_statements(
    config: dict[str, Any],
) -> tuple[str, ...]:
    """Generate dataset-level BigQuery GRANT statements."""

    project_id = config["project"]["project_id"]

    accounts = config["service_accounts"]

    datasets = config["bigquery"]["datasets"]

    statements = []

    for dataset_name, dataset in datasets.items():

        for binding in dataset.get("bindings", []):

            account = accounts[
                binding["service_account"]
            ]

            email = get_service_account_email(
                project_id,
                account["account_id"],
            )

            role = binding["role"]

            statement = (
                f"GRANT `{role}`\n"
                f"ON SCHEMA "
                f"`{project_id}.{dataset_name}`\n"
                f'TO "serviceAccount:{email}";'
            )

            statements.append(statement)

    return tuple(statements)


def build_iam_plan(
    config: dict[str, Any],
) -> IAMPlan:
    """Validate configuration and generate an IAM plan."""

    validate_iam_config(config)

    return IAMPlan(
        service_account_commands=(
            build_service_account_commands(config)
        ),
        project_iam_commands=(
            build_project_iam_commands(config)
        ),
        storage_iam_commands=(
            build_storage_iam_commands(config)
        ),
        bigquery_grant_statements=(
            build_bigquery_grant_statements(config)
        ),
    )