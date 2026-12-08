"""Common queries for employees and teams."""
from .sql_execution import QueryMixin


class QueryBase(QueryMixin):
    name = ''

    def names(self):
        return []

    def _entity_table(self):
        if self.name not in ('employee', 'team'):
            raise ValueError('Expected an employee or team query class')
        return self.name

    def event_counts(self, id):
        table = self._entity_table()
        return self.pandas_query(f'''
            SELECT e.event_date,
                   SUM(e.positive_events) AS positive_events,
                   SUM(e.negative_events) AS negative_events
            FROM {table} AS t
            JOIN employee_events AS e USING ({table}_id)
            WHERE t.{table}_id = ?
            GROUP BY e.event_date
            ORDER BY e.event_date
        ''', (int(id),))

    def notes(self, id):
        table = self._entity_table()
        return self.pandas_query(f'''
            SELECT n.note_date, n.note
            FROM {table} AS t
            JOIN notes AS n USING ({table}_id)
            WHERE t.{table}_id = ?
            ORDER BY n.note_date DESC
        ''', (int(id),))
