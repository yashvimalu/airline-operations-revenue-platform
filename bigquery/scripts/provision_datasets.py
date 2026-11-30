import argparse
import json
import logging

from dataclasses import asdict
from pathlib import Path

from bigquery.scripts.dataset_config import (
    DatasetConfigurationError,
    load_dataset_config,
)

from bigquery.scripts.dataset_ddl import (
    DatasetPlan,
    build_dataset_plan,
)

from infrastructure.iam.config_validator import (
    IAMConfigurationError,
    load_iam_config,
)


logger = logging.getLogger(__name__)

DEFAULT_CONFIG = Path("config/bigquery.yaml")
DEFAULT_IAM_CONFIG = Path("config/iam.yaml")
DEFAULT_OUTPUT_DIR = Path("dist/bigquery")


def render_manifest(plan: DatasetPlan) -> str:
    """Generate dataset deployment metadata."""

    manifest = {
        "version": "1.0.0",
        "mode": "preview",
        "project_id": plan.project_id,
        "location": plan.location,
        "total_datasets": plan.total_datasets,
        "cloud_operations_executed": 0,
        "datasets": [
            asdict(dataset)
            for dataset in plan.datasets
        ],
    }

    return json.dumps(manifest, indent=4) + "\n"


def write_artifacts(
    plan: DatasetPlan,
    output_dir: str | Path,
) -> tuple[Path, ...]:
    """Write dataset deployment files locally."""

    output_dir = Path(output_dir)

    output_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    written_files = []

    for index, dataset in enumerate(
        plan.datasets,
        start=1,
    ):

        filename = (
            f"{index:02d}_create_"
            f"{dataset.dataset_id}_dataset.sql"
        )

        path = output_dir / filename

        content = (
            "-- Auto-generated BigQuery dataset DDL\n"
            "-- CLOUD REFERENCE ONLY\n"
            "-- No cloud operations have been executed.\n\n"
            + dataset.ddl
        )

        path.write_text(
            content,
            encoding="utf-8",
        )

        written_files.append(path)

        logger.info(
            "Generated dataset DDL: %s",
            path,
        )

    manifest_path = (
        output_dir / "dataset_manifest.json"
    )

    manifest_path.write_text(
        render_manifest(plan),
        encoding="utf-8",
    )

    written_files.append(manifest_path)

    return tuple(written_files)


def parse_arguments(
    argv: list[str] | None = None,
) -> argparse.Namespace:

    parser = argparse.ArgumentParser(
        description=(
            "Generate offline BigQuery dataset "
            "deployment artifacts"
        )
    )

    parser.add_argument(
        "--config",
        type=Path,
        default=DEFAULT_CONFIG,
    )

    parser.add_argument(
        "--iam-config",
        type=Path,
        default=DEFAULT_IAM_CONFIG,
    )

    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
    )

    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:

    logging.basicConfig(
        level=logging.INFO,
        format=(
            "%(asctime)s | %(levelname)s | %(message)s"
        ),
    )

    args = parse_arguments(argv)

    try:

        logger.info(
            "Starting BigQuery dataset provisioning preview"
        )

        config = load_dataset_config(args.config)

        iam_config = load_iam_config(args.iam_config)

        plan = build_dataset_plan(
            config,
            iam_config,
        )

        logger.info(
            "IAM and BigQuery configuration consistency passed"
        )

        files = write_artifacts(
            plan,
            args.output_dir,
        )

        logger.info(
            "Total planned datasets: %s",
            plan.total_datasets,
        )

        logger.info(
            "Generated artifacts: %s",
            len(files),
        )

        logger.info("Cloud operations executed: 0")

        logger.info(
            "Dataset provisioning preview completed"
        )

        return 0

    except (
        DatasetConfigurationError,
        IAMConfigurationError,
        OSError,
    ) as exc:

        logger.error(
            "Dataset provisioning failed: %s",
            exc,
        )

        return 1


if __name__ == "__main__":
    raise SystemExit(main())