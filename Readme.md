# Airline Operations & Revenue Intelligence Platform

An end-to-end Data Engineering portfolio project that simulates airline operations, processes flight data, and builds analytical datasets for operational performance and revenue intelligence.

The project demonstrates batch data engineering using Python, PySpark, SQL, DuckDB, and Google Cloud Platform (GCP) technologies, with an emphasis on data quality, scalable transformations, warehouse modelling, testing, and automation.

**Project Status:** Local pipeline and analytics implementation in progress. GCP deployment has not been executed.

---

## 1. Project Objectives

- Generate reproducible synthetic airline flight data.
- Implement data ingestion and validation workflows.
- Process flight records using PySpark.
- Apply schema enforcement, deduplication, and data quality checks.
- Store curated datasets in partitioned Parquet format.
- Build a local analytical warehouse using DuckDB.
- Develop airline, route, and monthly revenue analytics.
- Prepare BigQuery datasets and infrastructure configuration for future deployment.
- Implement automated unit testing and CI/CD practices.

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
             Ingestion & Validation
                     |
                     v
              PySpark Processing
          (Schema / Quality / Metrics)
                     |
                     v
             Curated Parquet Data
                     |
                     v
              DuckDB Warehouse
                     |
          +----------+----------+
          |          |          |
          v          v          v
       Airline     Route      Monthly
     Performance Performance  Revenue
       Analytics  Analytics  Analytics
```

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

       Airflow / Cloud Composer
       orchestrates batch jobs

       Terraform manages infrastructure
```

The GCP architecture represents the intended deployment design. Cloud deployment and live integration have not been verified.

## 3. Technology Stack

| Category | Technologies |
|---|---|
| Programming | Python 3.11 |
| Data Processing | Apache Spark, PySpark |
| Data Formats | CSV, Parquet |
| Local Warehouse | DuckDB |
| Cloud Platform | Google Cloud Platform |
| Cloud Storage | Google Cloud Storage |
| Cloud Warehouse | BigQuery |
| Orchestration | Apache Airflow, Cloud Composer |
| Spark Infrastructure | Dataproc |
| Infrastructure as Code | Terraform |
| Testing | pytest |
| Version Control | Git, GitHub |

## 4. Implemented Features

### Data Generation
- Reproducible synthetic flight generation.
- Airport reference validation.
- Unique flight identifiers.
- Valid three-letter airport codes.
- Synthetic operational and financial attributes for analytical demonstrations.

### PySpark Processing
- Contract-driven schema enforcement.
- Data type conversion and error detection.
- Flight record validation.
- Duplicate handling.
- Departure and arrival delay calculations.
- Flight duration calculations.
- On-time performance indicators.
- Airport-based route distance calculations.
- Partitioned Parquet writing.

### Local Data Warehouse

DuckDB provides a lightweight local analytical environment without requiring GCP resources.

Three schemas are initialized:

- `airline_staging`
- `airline_warehouse`
- `airline_analytics`

The local pipeline loads partitioned Parquet data into staging, transforms it into warehouse tables, and builds analytical datasets.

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

Revenue and operating cost in the demo warehouse are synthetic fields generated specifically for portfolio analytics. They are not part of the original flight operations data contract.

## 5. Repository Structure

```text
airline-operations-revenue-platform/
|
├── config/
|   ├── dev.yaml
|   ├── gcp.yaml
|   └── bigquery.yaml
|
├── generators/
|   └── flight_generator.py
|
├── ingestion/
|   ├── extractors/
|   ├── sources/
|   └── validators/
|
├── spark/
|   ├── jobs/
|   ├── transformations/
|   ├── utils/
|   └── contracts/
|
├── warehouse/
|   └── local/
|       ├── connection.py
|       ├── flight_loader.py
|       ├── analytics.py
|       └── generators/
|           └── flight_fixtures.py
|
├── bigquery/
|   └── scripts/
|
├── infrastructure/
|   ├── iam/
|   └── terraform/
|
├── data/
|   ├── raw/
|   ├── processed/
|   ├── sample/
|   ├── fixtures/
|   └── warehouse/
|
├── data_quality/
|
├── dags/
|
├── docs/
|   └── data_contracts/
|
├── scripts/
|
├── tests/
|   ├── unit/
|   └── integration/
|
└── README.md
```

## 6. Local Development

### Prerequisites

- Python 3.11
- Java 17 for local Spark execution
- Git
- Required Python dependencies

### Environment Setup

Clone the repository:

```powershell
git clone <your-github-repository-url>
cd airline-operations-revenue-platform
```

Create and activate a virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Install dependencies using the project's dependency configuration.

### Generate Synthetic Flight Data

```powershell
python -m generators.flight_generator
```

### Generate Local Analytical Fixtures

```powershell
@'
from pathlib import Path
import duckdb

from warehouse.local.generators.flight_fixtures import (
    generate_flight_fixtures
)

df = generate_flight_fixtures(1000)

output = Path("data/fixtures/demo_flights")
output.mkdir(parents=True, exist_ok=True)

con = duckdb.connect(":memory:")
con.register("flights_df", df)

con.execute(f"""
    COPY flights_df TO '{output.as_posix()}'
    (FORMAT PARQUET, PARTITION_BY (flight_year, flight_month),
     OVERWRITE_OR_IGNORE)
""")

con.close()
print(f"Generated {len(df)} records")
'@ | python -
```

### Load Data into DuckDB

```powershell
@'
from warehouse.local.flight_loader import load_flights

print(f"Loaded {load_flights()} flights")
'@ | python -
```

### Build Analytical Tables

```powershell
@'
from warehouse.local.analytics import build_analytics

build_analytics()
print("Analytics tables created")
'@ | python -
```

### Run Warehouse Tests

```powershell
python -m pytest tests/unit/warehouse -q
```

### Run Unit Tests

```powershell
python -m pytest tests/unit -q
```

**Windows note:** Local Spark Parquet write tests require a compatible Hadoop Windows environment (`HADOOP_HOME` and `winutils.exe`). These environment-dependent tests are currently excluded from the verified passing test count. The DuckDB warehouse tests run independently of this setup.

## 7. Data Warehouse Integrity

The local warehouse has been validated with 1,000 synthetic flight records.

| Validation | Result |
|---|---:|
| Staging records | 1,000 |
| Warehouse records | 1,000 |
| Duplicate flight IDs | 0 |
| Null revenue records | 0 |
| Profit calculation mismatches | 0 |

Automated warehouse tests cover:
- Staging and warehouse record counts.
- Duplicate flight identifiers.
- Analytical table population.
- Profit calculations.
- Monthly revenue reconciliation.

## 8. GCP Deployment Preparation

The project includes configuration and scripts for preparing:

- BigQuery datasets.
- External Parquet table definitions.
- IAM service accounts and role bindings.
- Storage access permissions.
- Dataset provisioning SQL.
- Infrastructure deployment planning.

**Cloud deployment has not been executed.** GCP commands and SQL are maintained as deployment references; local development and testing do not require running billable cloud resources.

## 9. Engineering Principles

- Modular and reusable Python components.
- Configuration-driven execution.
- Contract-based data validation.
- Idempotent warehouse table creation.
- Separation of staging, warehouse, and analytics layers.
- Reproducible synthetic datasets.
- Automated testing and data reconciliation.
- Cost-conscious cloud architecture.

## 10. Development Roadmap

- [x] Repository foundation and configuration.
- [x] Synthetic flight data generation.
- [x] Flight data contracts.
- [x] PySpark transformation components.
- [x] Data validation and deduplication.
- [x] Partitioned Parquet writer implementation.
- [x] BigQuery dataset configuration and DDL generation.
- [x] IAM configuration and deployment planning.
- [x] DuckDB local warehouse.
- [x] Local staging and warehouse loading.
- [x] Airline, route, and monthly revenue analytics.
- [x] Automated local warehouse tests.
- [ ] Complete local CI/CD pipeline.
- [ ] Airflow DAG implementation and testing.
- [ ] Terraform infrastructure completion.
- [ ] BigQuery integration testing.
- [ ] End-to-end GCP deployment.
- [ ] Reporting and visualization layer.

---

## Project Goal

Build a production-oriented airline data engineering platform that demonstrates practical skills in Python, PySpark, SQL, data warehousing, orchestration, cloud architecture, data quality, and automated testing.