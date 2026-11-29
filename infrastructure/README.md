# IAM and Security Management

## Overview

The IAM module provides configuration-driven identity and access management for the Airline Operations & Revenue Intelligence Platform on Google Cloud.

The module generates deployment instructions locally without authenticating to Google Cloud or executing cloud operations.

## Features

- Centralized YAML-based IAM configuration.
- Environment variable resolution.
- Service account lifecycle instructions.
- Project-level IAM role assignments.
- Cloud Storage bucket-level permissions.
- BigQuery dataset-level permissions.
- Role allowlisting and configuration validation.
- Immutable deployment plans.
- Preview-first deployment artifacts.
- Automated unit testing.

## Components

| Component | Responsibility |
|---|---|
| config/iam.yaml | Centralized IAM configuration |
| config_validator.py | Configuration and security validation |
| command_builder.py | IAM command and SQL generation |
| setup_iam.py | CLI and deployment artifact generation |

## Local Usage

Set a demonstration project ID:

```powershell
$env:GCP_PROJECT_ID = "airline-local-demo"
```

Generate deployment artifacts:

```powershell
python -m infrastructure.iam.setup_iam --config config/iam.yaml --output-dir dist/iam
```

## Generated Artifacts

- 01_create_service_accounts.ps1
- 02_grant_project_roles.ps1
- 03_grant_storage_roles.ps1
- 04_grant_dataset_permissions.sql
- iam_plan.json

## Security Principles

- Principle of least privilege.
- Dedicated workload identities.
- Resource-level permission assignments.
- No service account key generation.
- No primitive IAM roles.
- Separation of processing and analytics identities.
- Explicit deployment execution controls.

## Testing

```powershell
python -m pytest tests/unit/infrastructure/ -v
```

The IAM module has passed 53 local unit tests covering configuration validation, command generation and deployment artifact generation.

## Deployment Status

Local implementation and unit testing are complete.

Live GCP deployment, effective IAM permission verification and cloud integration testing remain pending.

Generated deployment artifacts are intended for review and future deployment only.