"""Database schema and query API checks."""
from contextlib import closing
from pathlib import Path
from sqlite3 import connect

import pytest
from employee_events import Employee, Team

project_root = Path(__file__).resolve().parents[1]


@pytest.fixture
def db_path():
    return project_root / 'python-package' / 'employee_events' / 'employee_events.db'


def test_db_exists(db_path):
    assert db_path.is_file()



@pytest.fixture
def db_conn(db_path):
    with closing(connect(db_path.as_uri() + '?mode=ro', uri=True)) as connection:
        yield connection



@pytest.fixture
def table_names(db_conn):
    rows = db_conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
    return [row[0] for row in rows]


def test_employee_table_exists(table_names):
    assert 'employee' in table_names


def test_team_table_exists(table_names):
    assert 'team' in table_names


def test_employee_events_table_exists(table_names):
    assert 'employee_events' in table_names



@pytest.mark.parametrize('model', [Employee(), Team()])
def test_query_api(model):
    names = model.names()
    assert names
    name, entity_id = names[0]
    assert model.username(entity_id) == [(name,)]
    assert list(model.event_counts(entity_id).columns) == [
        'event_date', 'positive_events', 'negative_events']
    assert list(model.notes(entity_id).columns) == ['note_date', 'note']
    assert list(model.model_data(entity_id).columns) == ['positive_events', 'negative_events']
