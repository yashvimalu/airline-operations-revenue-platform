# IAM Architecture

## Objective

Design a secure and maintainable identity and access management architecture for the airline data engineering platform.

## Workload Identities

| Identity | Responsibility | Status |
|---|---|---|
| airline-dataproc-sa | Distributed Spark processing | Defined |
| airline-bigquery-sa | Warehouse loading and SQL transformations | Defined |
| airline-composer-sa | Workflow orchestration | Deferred |

## Project-Level Permissions

| Service Account | Role |
|---|---|
| Dataproc | roles/dataproc.worker |
| BigQuery | roles/bigquery.jobUser |
| Composer (future) | roles/composer.worker |

## Storage Access Matrix

| Storage Layer | Dataproc | BigQuery |
|---|---|---|
| Raw | Object Viewer | No explicit grant |
| Curated | Object User | Object Viewer |
| Quarantine | Object User | No explicit grant |
| Artifacts | Object Viewer | No explicit grant |

## BigQuery Access Matrix

| Dataset | BigQuery Service Account |
|---|---|
| airline_staging | Data Editor |
| airline_warehouse | Data Editor |
| airline_analytics | Data Editor |

## Architecture Decisions

### Dedicated Service Accounts

Each workload uses a separate identity to improve auditability, reduce unnecessary permissions and limit the impact of compromised credentials.

### Separate Storage Buckets

The target architecture separates raw, curated, quarantine and deployment artifacts into independent buckets.

This simplifies resource-level IAM policies and enables independent lifecycle and retention policies.

The existing single-bucket Spark configuration must be aligned with this target architecture before cloud deployment.

### Dataset-Level BigQuery Permissions

BigQuery Job User is granted at the project level, while Data Editor is granted at the dataset level.

This separates query execution permissions from data access permissions.

### Keyless Authentication

Long-lived service account keys are excluded from the deployment design. Future workload authentication should use attached service accounts or short-lived impersonated credentials.

### Offline Deployment Preview

IAM deployment instructions are generated locally to support security review, repeatable testing and cost-controlled development.

## Known Limitations

- Effective permissions and inherited IAM policies have not been verified.
- Organization-level security policies have not been evaluated.
- Composer impersonation permissions remain pending.
- Dataproc runtime and temporary storage permissions require integration testing.
- Live cloud deployment remains unverified.
- Terraform-based state and drift management will be implemented separately.