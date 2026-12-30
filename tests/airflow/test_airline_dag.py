
from pathlib import Path

from airflow.models import DagBag


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DAG_FOLDER = PROJECT_ROOT / "dags"


def load_airline_dag():
    dag_bag = DagBag(dag_folder=str(DAG_FOLDER))

    assert not dag_bag.import_errors, (
        f"DAG import errors: {dag_bag.import_errors}"
    )

    assert "airline_operations_pipeline" in dag_bag.dags

    return dag_bag.dags["airline_operations_pipeline"]


def test_airline_dag_contains_expected_tasks():
    dag = load_airline_dag()

    expected_tasks = {
        "generate_flight_data",
        "load_staging",
        "validate_flight_data",
        "build_warehouse",
        "reconcile_warehouse",
        "generate_data_quality_report"
    }

    assert {task.task_id for task in dag.tasks} == expected_tasks


def test_airline_dag_task_dependencies():
    dag = load_airline_dag()

    expected_dependencies = {
        "generate_flight_data": {"load_staging"},
        "load_staging": {"validate_flight_data"},
        "validate_flight_data": {"build_warehouse"},
        "build_warehouse": {"generate_data_quality_report"},
        "generate_data_quality_report": {"reconcile_warehouse"},
        "reconcile_warehouse": set(),
    }
    for task_id, expected_downstream in expected_dependencies.items():
        assert (
            dag.get_task(task_id).downstream_task_ids
            == expected_downstream
        )


def test_airline_dag_is_manually_triggered():
    dag = load_airline_dag()

    assert dag.schedule is None
    assert dag.catchup is False


def test_airline_dag_loads_without_import_errors():
    dag = load_airline_dag()

    assert dag.dag_id == "airline_operations_pipeline"
