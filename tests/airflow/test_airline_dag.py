
from pathlib import Path

from airflow.models import DagBag


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DAG_FOLDER = PROJECT_ROOT / "dags"


def test_airline_dag_loads_without_import_errors():
    dag_bag = DagBag(dag_folder=str(DAG_FOLDER))

    assert not dag_bag.import_errors
    assert "airline_operations_pipeline" in dag_bag.dags


def test_airline_dag_contains_expected_tasks():
    dag_bag = DagBag(dag_folder=str(DAG_FOLDER))
    dag = dag_bag.dags["airline_operations_pipeline"]

    expected_tasks = {
        "generate_flight_data",
        "load_staging",
        "build_warehouse",
    }

    assert {task.task_id for task in dag.tasks} == expected_tasks


def test_airline_dag_task_dependencies():
    dag_bag = DagBag(dag_folder=str(DAG_FOLDER))
    dag = dag_bag.dags["airline_operations_pipeline"]

    assert dag.get_task("generate_flight_data").downstream_task_ids == {
        "load_staging"
    }

    assert dag.get_task("load_staging").downstream_task_ids == {
        "build_warehouse"
    }


def test_airline_dag_is_manually_triggered():
    dag_bag = DagBag(dag_folder=str(DAG_FOLDER))
    dag = dag_bag.dags["airline_operations_pipeline"]

    assert dag.schedule is None
    assert dag.catchup is False
