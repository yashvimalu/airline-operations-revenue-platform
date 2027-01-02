# Airline Operations & Revenue Intelligence Platform

An end-to-end Data Engineering portfolio project that simulates airline operations, processes flight data, and builds analytical datasets for operational performance and revenue intelligence.

The platform demonstrates batch data engineering using **Python, PySpark, Apache Airflow, SQL, DuckDB, and Google Cloud Platform (GCP) technologies**. It focuses on data ingestion, contract-driven validation, scalable transformations, warehouse modelling, data quality, reconciliation, and automated testing.

**Project Status:** Local implementation and CI pipeline completed. GCP deployment has not been performed.

---

## 1. Project Objectives

- Generate reproducible synthetic airline flight data.
- Implement modular data ingestion and validation workflows.
- Process flight records using PySpark.
- Apply schema enforcement, deduplication, and data quality checks.
- Separate valid records from rejected records using quarantine handling.
- Store curated datasets in partitioned Parquet format.
- Build a local analytical warehouse using DuckDB.
- Develop airline, route, and monthly revenue analytics.
- Orchestrate batch workflows using Apache Airflow.
- Implement automated unit and integration testing with GitHub Actions.
- Prepare a target GCP architecture for future deployment.

## 2. Architecture

### Local development architecture

```text
           Synthetic Data Generators
                      |
                      v
               Raw Flight Data
                    (CSV)
                      |
                      v
              Ingestion Layer
                      |
                      v
             Schema Enforcement
                      |
                      v
             PySpark Processing
          /          |           \
         v           v            v
   Validation   Deduplication   Metrics
         |           |
         v           v
    Valid Data   Quarantine Data
         |
         v
   Curated Parquet
         |
         v
    DuckDB Warehouse
         |
         v
    Analytical Models
      /      |       \
     v       v        v
  Airline  Route   Monthly
Performance Analysis Revenue
```

Apache Airflow orchestrates the local analytical workflow, including data generation, staging, validation, warehouse construction, data quality checks, and reconciliation.

### Target GCP architecture

```text
        Python Data Generators
                  |
                  v
       Google Cloud Storage
                  |
                  v
         Dataproc / PySpark
                  |
                  v
        Curated Parquet in GCS
                  |
                  v
              BigQuery
                  |
                  v
         Analytical Data Models
                  |
                  v
          Reporting Layer

       Cloud Composer / Airflow
          Batch Orchestration

       Terraform
       Infrastructure Management
```

The GCP architecture represents the intended deployment design. Cloud deployment and live integration have not been performed or verified.

## 3. Technology Stack

| Category | Technologies |
|---|---|
| Programming | Python 3.11 |
| Data Processing | Apache Spark, PySpark |
| Data Formats | CSV, Parquet |
| Local Warehouse | DuckDB |
| Query Language | SQL |
| Orchestration | Apache Airflow |
| Cloud Platform | Google Cloud Platform |
| Cloud Storage | Google Cloud Storage |
| Cloud Warehouse | BigQuery |
| Cloud Processing | Dataproc |
| Cloud Orchestration | Cloud Composer |
| Infrastructure as Code | Terraform |
| Testing | pytest |
| CI/CD | GitHub Actions |
| Version Control | Git, GitHub |

## 4. Implemented Features

### Synthetic Data Generation
- Reproducible synthetic flight data generation.
- Airport reference data and route validation.
- Unique flight identifiers.
- Valid airport codes and flight attributes.
- Synthetic operational and financial attributes for analytical demonstrations.

### Data Ingestion and Processing
- Modular CSV ingestion.
- Contract-driven schema enforcement.
- Data type conversion and error detection.
- Configurable flight validation rules.
- Duplicate flight record handling.
- Valid and invalid record separation.
- Quarantine dataset generation.
- Partitioned Parquet output.

### PySpark Transformations
- Departure and arrival delay calculations.
- Flight duration calculations.
- On-time performance indicators.
- Airport-based route distance calculations.
- Curated operational datasets.

### Data Quality and Reconciliation
- Required-field validation.
- Allowed-value and format validation.
- Numeric and cross-field validation.
- Duplicate detection.
- Rejected-record tracking.
- Raw-to-curated data reconciliation.
- Warehouse-level integrity checks.

### Local Data Warehouse

DuckDB provides a lightweight analytical environment without requiring cloud infrastructure.

The warehouse uses three logical schemas:

- `airline_staging`
- `airline_warehouse`
- `airline_analytics`

The workflow loads partitioned Parquet data into staging, builds warehouse tables, and generates analytical datasets.

### Analytical Models

**Airline Performance**
- Total flights
- Cancelled flights
- Completion rate
- Average departure delay
- Total revenue
- Total profit

**Route Performance**
- Origin and destination airports
- Flight volume
- Average arrival delay
- Total revenue

**Monthly Revenue**
- Year and month
- Airline
- Flight volume
- Total revenue
- Operating cost
- Profit

Revenue and operating cost are synthetic fields generated specifically for portfolio analytics. They are not part of the original flight operations data contract.

### Workflow Orchestration

The Apache Airflow DAG orchestrates the local warehouse workflow through tasks for:

1. Flight data generation.
2. Staging data loading.
3. Flight data validation.
4. Warehouse construction.
5. Data quality reporting.
6. Warehouse reconciliation.

The workflow includes task dependencies and failure handling.

### Automated Testing and CI/CD

- Unit tests for data processing and warehouse components.
- Spark integration tests for the flight processing pipeline.
- End-to-end DuckDB pipeline integration tests.
- Data quality and reconciliation tests.
- Airflow DAG validation.
- Automated test execution through GitHub Actions.

Spark integration tests are executed in the Ubuntu CI environment. Native Windows Spark execution may require additional Hadoop configuration.

## 5. Repository Structure

```text
airline-operations-revenue-platform/
|
├── config/
├── generators/
├── ingestion/
│   ├── extractors/
│   ├── sources/
│   └── validators/
|
├── spark/
│   ├── jobs/
│   ├── transformations/
│   ├── utils/
│   └── contracts/
|
├── warehouse/
│   └── local/
│       ├── connection.py
│       ├── flight_loader.py
│       ├── analytics.py
│       └── generators/
|
├── bigquery/
│   └── scripts/
|
├── infrastructure/
│   ├── iam/
│   └── terraform/
|
├── data/
│   ├── raw/
│   ├── processed/
│   ├── sample/
│   ├── fixtures/
│   └── warehouse/
|
├── data_quality/
├── dags/
├── docs/
│   └── data_contracts/
|
├── scripts/
├── tests/
│   ├── unit/
│   ├── integration/
│   └── airflow/
|
├── .github/
│   └── workflows/
|
├── requirements.txt
└── README.md
```

## 6. Local Development

### Prerequisites

- Python 3.11
- Java 17 for local Spark execution
- Git
- Project dependencies

### Environment Setup

Clone the repository:

```powershell
git clone https://github.com/yashvimalu/airline-operations-revenue-platform.git
cd airline-operations-revenue-platform
```

Create and activate a virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```powershell
pip install -r requirements.txt
```

### Generate Synthetic Flight Data

```powershell
python -m generators.flight_generator
```

### Run the Warehouse Workflow

Generate analytical fixtures, load staging data, and build analytics using the local warehouse modules.

The Airflow DAG provides the orchestrated workflow. Individual modules can also be executed independently for development and testing.

### Run Tests

Run all unit tests:

```powershell
python -m pytest tests/unit -q
```

Run integration tests:

```powershell
python -m pytest tests/integration -v
```

Run Airflow tests:

```powershell
python -m pytest tests/airflow -v
```

The GitHub Actions workflow provides the automated CI environment, including Spark integration tests on Ubuntu.

## 7. Data Warehouse Integrity

The local warehouse has been validated using 1,000 synthetic flight records.

| Validation | Result |
|---|---:|
| Staging records | 1,000 |
| Warehouse records | 1,000 |
| Duplicate flight IDs | 0 |
| Null revenue records | 0 |
| Profit calculation mismatches | 0 |

Automated tests cover:

- Staging and warehouse record counts.
- Duplicate flight identifiers.
- Analytical table population.
- Profit calculations.
- Monthly revenue reconciliation.
- Invalid airport routes.
- Invalid passenger counts.
- Empty input handling.

## 8. GCP Deployment Preparation

The repository includes configuration and deployment references for:

- BigQuery datasets and SQL definitions.
- External Parquet table definitions.
- IAM service accounts and role bindings.
- Cloud Storage access permissions.
- Infrastructure configuration using Terraform.

**Important:** GCP deployment has not been executed. The local implementation and automated tests do not require billable cloud resources.

## 9. Engineering Principles

- Modular and reusable Python components.
- Configuration-driven processing.
- Contract-based data validation.
- Separation of staging, warehouse, and analytics layers.
- Idempotent warehouse operations.
- Reproducible synthetic datasets.
- Data quality monitoring and reconciliation.
- Automated testing and CI/CD.
- Cost-conscious cloud architecture.

## 10. Project Completion

- [x] Repository foundation and configuration.
- [x] Synthetic flight data generation.
- [x] Flight data contracts.
- [x] PySpark transformation components.
- [x] Schema enforcement and validation.
- [x] Deduplication and quarantine handling.
- [x] Partitioned Parquet processing.
- [x] BigQuery configuration and DDL references.
- [x] IAM configuration and deployment planning.
- [x] DuckDB local warehouse.
- [x] Staging and warehouse loading.
- [x] Airline, route, and monthly revenue analytics.
- [x] Data quality and reconciliation.
- [x] Apache Airflow DAG implementation.
- [x] Unit and integration tests.
- [x] Airflow DAG validation.
- [x] GitHub Actions CI pipeline.
- [ ] Terraform deployment validation.
- [ ] BigQuery integration testing.
- [ ] End-to-end GCP deployment.
- [ ] Reporting and visualization layer.

---

## Project Goal

Demonstrate practical Data Engineering skills through an end-to-end airline operations and revenue analytics platform, covering data generation, ingestion, distributed processing, data quality, warehouse modelling, orchestration, automated testing, and cloud architecture design.
