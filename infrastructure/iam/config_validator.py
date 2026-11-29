import os
import re
import logging

from pathlib import Path
from typing import Any

import yaml


logger = logging.getLogger(__name__)


class IAMConfigurationError(ValueError):
    """Raised when IAM configuration is invalid."""


REQUIRED_SECTIONS = {
    "version",
    "project",
    "security",
    "service_accounts",
    "storage",
    "bigquery",
}

PROJECT_ROLES = {
    "roles/dataproc.worker",
    "roles/bigquery.jobUser",
    "roles/composer.worker",
}

STORAGE_ROLES = {
    "roles/storage.objectViewer",
    "roles/storage.objectCreator",
    "roles/storage.objectUser",
}

BIGQUERY_ROLES = {
    "roles/bigquery.dataEditor",
    "roles/bigquery.dataViewer",
}

FORBIDDEN_ROLES = {
    "roles/owner",
    "roles/editor",
    "roles/viewer",
}

PROJECT_ID_PATTERN = re.compile(
    r"^[a-z][a-z0-9-]{4,28}[a-z0-9]$"
)

SERVICE_ACCOUNT_PATTERN = re.compile(
    r"^[a-z][a-z0-9-]{4,28}[a-z0-9]$"
)

ENV_VARIABLE_PATTERN = re.compile(
    r"\$\{([A-Za-z_][A-Za-z0-9_]*)\}"
)

def resolve_environment_variables(value: Any) -> Any:
    """Recursively resolve environment variable placeholders."""

    if isinstance(value, dict):
        return {
            key: resolve_environment_variables(item)
            for key, item in value.items()
        }

    if isinstance(value, list):
        return [
            resolve_environment_variables(item)
            for item in value
        ]

    if isinstance(value, str):

        def replace_variable(match: re.Match) -> str:
            variable_name = match.group(1)
            variable_value = os.getenv(variable_name)

            if not variable_value:
                raise IAMConfigurationError(
                    f"Missing environment variable: "
                    f"{variable_name}"
                )

            return variable_value

        return ENV_VARIABLE_PATTERN.sub(
            replace_variable,
            value,
        )

    return value


def load_iam_config(
    config_path: str | Path,
) -> dict[str, Any]:
    """Load, resolve and validate IAM configuration."""

    path = Path(config_path)

    if not path.is_file():
        raise IAMConfigurationError(
            f"IAM configuration file not found: {path}"
        )

    try:
        with path.open("r", encoding="utf-8") as file:
            config = yaml.safe_load(file)

    except (yaml.YAMLError, OSError) as exc:
        raise IAMConfigurationError(
            f"Unable to load IAM configuration: {exc}"
        ) from exc

    if not isinstance(config, dict):
        raise IAMConfigurationError(
            "IAM configuration must be a YAML mapping"
        )

    config = resolve_environment_variables(config)

    validate_iam_config(config)

    logger.info("IAM configuration validated successfully")

    return config

    
def require_mapping(
    value: Any,
    field_name: str,
) -> dict:
    """Ensure a configuration field is a mapping."""

    if not isinstance(value, dict):
        raise IAMConfigurationError(
            f"{field_name} must be a mapping"
        )

    return value


def validate_project(config: dict) -> None:
    project = require_mapping(
        config["project"],
        "project",
    )

    project_id = project.get("project_id")

    if (
        not isinstance(project_id, str)
        or not PROJECT_ID_PATTERN.fullmatch(project_id)
    ):
        raise IAMConfigurationError(
            f"Invalid GCP project ID: {project_id}"
        )

    region = project.get("region")

    if not isinstance(region, str) or not region.strip():
        raise IAMConfigurationError(
            "GCP region must be provided"
        )


def validate_security(config: dict) -> None:
    security = require_mapping(
        config["security"],
        "security",
    )

    if security.get("allow_service_account_keys") is not False:
        raise IAMConfigurationError(
            "Service account keys must remain disabled"
        )

    if security.get("allow_primitive_roles") is not False:
        raise IAMConfigurationError(
            "Primitive IAM roles must remain disabled"
        )

    if security.get("dry_run") is not True:
        raise IAMConfigurationError(
            "Only dry-run mode is supported"
        )


def validate_role(
    role: str,
    allowed_roles: set[str],
    context: str,
) -> None:

    if not isinstance(role, str):
        raise IAMConfigurationError(
            f"Invalid role type in {context}"
        )

    if role in FORBIDDEN_ROLES:
        raise IAMConfigurationError(
            f"Forbidden IAM role in {context}: {role}"
        )

    if role not in allowed_roles:
        raise IAMConfigurationError(
            f"Unsupported IAM role in {context}: {role}"
        )


def validate_service_accounts(config: dict) -> None:

    accounts = require_mapping(
        config["service_accounts"],
        "service_accounts",
    )

    if not accounts:
        raise IAMConfigurationError(
            "At least one service account is required"
        )

    account_ids = set()

    for alias, account in accounts.items():

        account = require_mapping(
            account,
            f"service_accounts.{alias}",
        )

        account_id = account.get("account_id")

        if (
            not isinstance(account_id, str)
            or not SERVICE_ACCOUNT_PATTERN.fullmatch(
                account_id
            )
        ):
            raise IAMConfigurationError(
                f"Invalid service account ID: {account_id}"
            )

        if account_id in account_ids:
            raise IAMConfigurationError(
                f"Duplicate service account ID: {account_id}"
            )

        account_ids.add(account_id)

        for field in ("display_name", "description"):

            value = account.get(field)

            if not isinstance(value, str) or not value.strip():
                raise IAMConfigurationError(
                    f"Invalid {field} for service account {alias}"
                )

        if not isinstance(account.get("enabled"), bool):
            raise IAMConfigurationError(
                f"Invalid enabled flag for {alias}"
            )

        roles = account.get("project_roles", [])

        if not isinstance(roles, list):
            raise IAMConfigurationError(
                f"project_roles must be a list for {alias}"
            )

        for role in roles:
            validate_role(
                role,
                PROJECT_ROLES,
                f"service account {alias}",
            )

def validate_bindings(
    bindings: list,
    accounts: dict,
    allowed_roles: set[str],
    resource_name: str,
) -> None:

    if not isinstance(bindings, list):
        raise IAMConfigurationError(
            f"Bindings must be a list: {resource_name}"
        )

    seen_bindings = set()

    for binding in bindings:

        binding = require_mapping(
            binding,
            f"binding for {resource_name}",
        )

        alias = binding.get("service_account")
        role = binding.get("role")

        if not isinstance(alias, str) or alias not in accounts:
            raise IAMConfigurationError(
                f"Unknown service account '{alias}' "
                f"in {resource_name}"
            )

        if not accounts[alias]["enabled"]:
            raise IAMConfigurationError(
                f"Disabled service account '{alias}' "
                f"in {resource_name}"
            )

        validate_role(
            role,
            allowed_roles,
            resource_name,
        )

        binding_key = (alias, role)

        if binding_key in seen_bindings:
            raise IAMConfigurationError(
                f"Duplicate IAM binding in {resource_name}: "
                f"{binding_key}"
            )

        seen_bindings.add(binding_key)

def validate_storage(config: dict) -> None:

    accounts = config["service_accounts"]

    storage = require_mapping(
        config["storage"],
        "storage",
    )

    buckets = require_mapping(
        storage.get("buckets"),
        "storage.buckets",
    )

    bucket_names = set()

    for alias, bucket in buckets.items():

        bucket = require_mapping(
            bucket,
            f"storage.buckets.{alias}",
        )

        bucket_name = bucket.get("name")

        if (
            not isinstance(bucket_name, str)
            or not re.fullmatch(
                r"[a-z0-9][a-z0-9-]{1,61}[a-z0-9]",
                bucket_name,
            )
        ):
            raise IAMConfigurationError(
                f"Invalid bucket name: {bucket_name}"
            )

        if bucket_name in bucket_names:
            raise IAMConfigurationError(
                f"Duplicate bucket name: {bucket_name}"
            )

        bucket_names.add(bucket_name)

        validate_bindings(
            bindings=bucket.get("bindings", []),
            accounts=accounts,
            allowed_roles=STORAGE_ROLES,
            resource_name=bucket_name,
        )


def validate_bigquery(config: dict) -> None:

    accounts = config["service_accounts"]

    bigquery = require_mapping(
        config["bigquery"],
        "bigquery",
    )

    datasets = require_mapping(
        bigquery.get("datasets"),
        "bigquery.datasets",
    )

    for dataset_name, dataset in datasets.items():

        if (
            not isinstance(dataset_name, str)
            or not re.fullmatch(
                r"[A-Za-z0-9_]{1,1024}",
                dataset_name,
            )
        ):
            raise IAMConfigurationError(
                f"Invalid dataset name: {dataset_name}"
            )

        dataset = require_mapping(
            dataset,
            f"bigquery.datasets.{dataset_name}",
        )

        validate_bindings(
            bindings=dataset.get("bindings", []),
            accounts=accounts,
            allowed_roles=BIGQUERY_ROLES,
            resource_name=dataset_name,
        )        

def validate_iam_config(config: dict) -> None:
    """Validate the complete IAM configuration."""

    require_mapping(config, "IAM configuration")

    missing_sections = REQUIRED_SECTIONS - config.keys()

    if missing_sections:
        raise IAMConfigurationError(
            f"Missing required sections: "
            f"{sorted(missing_sections)}"
        )

    if config["version"] != "1.0.0":
        raise IAMConfigurationError(
            f"Unsupported configuration version: "
            f"{config['version']}"
        )

    validate_project(config)
    validate_security(config)
    validate_service_accounts(config)
    validate_storage(config)
    validate_bigquery(config)        