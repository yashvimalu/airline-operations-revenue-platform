# IAM Deployment Runbook

## Purpose

Describe the prerequisites, local preview process and future deployment sequence for the IAM module.

## Current Execution Policy

The project is operating in local development mode.

Cloud deployment must not be performed until billing, resource availability and deployment approval have been reviewed.

## Future Cloud Prerequisites

- Active Google Cloud project.
- Required Google Cloud APIs enabled.
- Appropriate administrator permissions.
- Storage buckets provisioned.
- BigQuery datasets provisioned.
- Regional compatibility verified.
- Billing and budget controls reviewed.

## Local Deployment Preview

```powershell
$env:GCP_PROJECT_ID = "airline-local-demo"

python -m infrastructure.iam.setup_iam --config config/iam.yaml --output-dir dist/iam
```

## Deployment Review

Review the generated PowerShell scripts, SQL statements and JSON manifest.

Verify the following:

- Correct target project.
- Correct service account identities.
- Approved IAM roles.
- Correct storage bucket names.
- Correct BigQuery datasets.
- No service account key generation.
- No unexpected project-wide data access.

## Future Deployment Sequence

1. Verify cloud prerequisites.
2. Provision required storage buckets and datasets.
3. Create enabled service accounts.
4. Grant project-level permissions.
5. Grant storage-level permissions.
6. Apply BigQuery dataset-level permissions.
7. Verify effective IAM permissions.
8. Perform workload integration tests.

This sequence is provided for future reference only.

## Failure Handling

If a deployment operation fails, stop subsequent operations and inspect the error.

Previously successful IAM changes may remain applied. Review the actual resource state before retrying.

Service account creation is not fully idempotent.

## Rollback Strategy

For future cloud deployments, record existing IAM policies before applying changes.

Remove only bindings introduced by the deployment. Do not replace complete IAM policies or delete service accounts without reviewing their dependencies.

## Local Validation

```powershell
python -m pytest tests/unit/infrastructure/ -v
```

Expected result: 53 tests passed.

## Deployment Status

Local validation: Passed.

Cloud integration testing: Pending.

Production readiness: Not yet established.