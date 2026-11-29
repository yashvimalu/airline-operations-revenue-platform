import argparse
import json
import logging

from dataclasses import asdict
from pathlib import Path

from infrastructure.iam.config_validator import (
    IAMConfigurationError,
    load_iam_config,
)

from infrastructure.iam.command_builder import (
    IAMPlan,
    build_iam_plan,
)


logger = logging.getLogger(__name__)

DEFAULT_CONFIG = Path("config/iam.yaml")
DEFAULT_OUTPUT_DIR = Path("dist/iam")


def quote_powershell_argument(value: str) -> str:
    """Safely quote a PowerShell string argument."""

    escaped_value = value.replace("'", "''")

    return f"'{escaped_value}'"


def format_powershell_command(
    command: tuple[str, ...],
) -> str:
    """Convert command arguments into PowerShell syntax."""

    arguments = " ".join(
        quote_powershell_argument(argument)
        for argument in command
    )

    return f"& {arguments}"

def render_powershell_script(
    commands: tuple[tuple[str, ...], ...],
    description: str,
) -> str:
    """Generate a PowerShell script with a preview guard."""

    lines = [
        "# Auto-generated IAM deployment script",
        f"# {description}",
        "# Review before executing against GCP.",
        "",
        "param([switch]$Execute)",
        "",
        '$ErrorActionPreference = "Stop"',
        "",
        "if (-not $Execute) {",
        "    Write-Host 'PREVIEW MODE: No commands executed.'",
    ]

    for command in commands:

        formatted_command = format_powershell_command(
            command
        )

        lines.append(
            "    Write-Host "
            + quote_powershell_argument(formatted_command)
        )

    lines.extend([
        "    return",
        "}",
        "",
        "# Explicit execution mode",
        "",
    ])

    for command in commands:

        lines.append(
            format_powershell_command(command)
        )

        lines.extend([
            "if ($LASTEXITCODE -ne 0) {",
            "    throw 'IAM deployment command failed.'",
            "}",
            "",
        ])

    return "\n".join(lines) + "\n"


def render_bigquery_script(
    statements: tuple[str, ...],
) -> str:
    """Generate BigQuery dataset permission statements."""

    header = (
        "-- Auto-generated BigQuery IAM permissions\n"
        "-- CLOUD REFERENCE ONLY\n"
        "-- Review before executing against GCP.\n\n"
    )

    return header + "\n\n".join(statements) + "\n"


def render_manifest(plan: IAMPlan) -> str:
    """Generate a machine-readable deployment manifest."""

    manifest = {
        "version": "1.0.0",
        "mode": "preview",
        "cloud_operations_executed": 0,
        "total_planned_operations": plan.total_operations,
        "operation_counts": {
            "service_accounts": len(
                plan.service_account_commands
            ),
            "project_iam": len(
                plan.project_iam_commands
            ),
            "storage_iam": len(
                plan.storage_iam_commands
            ),
            "bigquery_grants": len(
                plan.bigquery_grant_statements
            ),
        },
        "plan": asdict(plan),
    }

    return json.dumps(manifest, indent=4) + "\n"


def write_deployment_artifacts(
    plan: IAMPlan,
    output_dir: str | Path,
) -> tuple[Path, ...]:
    """Write deployment artifacts to the local filesystem."""

    output_dir = Path(output_dir)

    output_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    artifacts = {
        "01_create_service_accounts.ps1":
            render_powershell_script(
                plan.service_account_commands,
                "Create enabled service accounts",
            ),

        "02_grant_project_roles.ps1":
            render_powershell_script(
                plan.project_iam_commands,
                "Grant project-level IAM roles",
            ),

        "03_grant_storage_roles.ps1":
            render_powershell_script(
                plan.storage_iam_commands,
                "Grant storage bucket permissions",
            ),

        "04_grant_dataset_permissions.sql":
            render_bigquery_script(
                plan.bigquery_grant_statements,
            ),

        "iam_plan.json":
            render_manifest(plan),
    }

    written_files = []

    for filename, content in artifacts.items():

        path = output_dir / filename

        path.write_text(
            content,
            encoding="utf-8-sig"
            if path.suffix == ".ps1"
            else "utf-8",
        )

        written_files.append(path)

        logger.info(
            "Generated artifact: %s",
            path,
        )

    return tuple(written_files)

def parse_arguments(
    argv: list[str] | None = None,
) -> argparse.Namespace:
    """Parse IAM deployment preview arguments."""

    parser = argparse.ArgumentParser(
        description=(
            "Generate offline GCP IAM deployment artifacts"
        )
    )

    parser.add_argument(
        "--config",
        type=Path,
        default=DEFAULT_CONFIG,
        help="Path to IAM configuration YAML",
    )

    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help="Directory for generated deployment artifacts",
    )

    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """Generate an offline IAM deployment preview."""

    logging.basicConfig(
        level=logging.INFO,
        format=(
            "%(asctime)s | %(levelname)s | %(message)s"
        ),
    )

    args = parse_arguments(argv)

    try:

        logger.info("Starting IAM deployment preview")

        config = load_iam_config(args.config)

        plan = build_iam_plan(config)

        files = write_deployment_artifacts(
            plan,
            args.output_dir,
        )

        logger.info(
            "Total planned operations: %s",
            plan.total_operations,
        )

        logger.info(
            "Generated artifacts: %s",
            len(files),
        )

        logger.info("Cloud operations executed: 0")

        logger.info(
            "IAM deployment preview completed successfully"
        )

        return 0

    except (IAMConfigurationError, OSError) as exc:

        logger.error(
            "IAM deployment preview failed: %s",
            exc,
        )

        return 1


if __name__ == "__main__":
    raise SystemExit(main())