"""FastHTML dashboard for employee and team performance."""
from fasthtml.common import FastHTML, H1, Div, Label, Style, RedirectResponse, serve
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter
import pandas as pd
from starlette.exceptions import HTTPException
from starlette.requests import Request

from employee_events import QueryBase, Employee, Team
from utils import load_model, project_root
from base_components import Dropdown, BaseComponent, Radio, MatplotlibViz, DataTable
from combined_components import FormGroup, CombinedComponent


class ReportDropdown(Dropdown):
    def build_component(self, entity_id, model):
        self.label = model.name.title()
        selected = str(entity_id) if entity_id is not None else None
        return super().build_component(selected, model)

    def component_data(self, entity_id, model):
        return model.names()


class Header(BaseComponent):
    def build_component(self, entity_id, model):
        return H1(f'{model.name.title()} Performance')


class LineChart(MatplotlibViz):
    def visualization(self, entity_id, model):
        data = model.event_counts(entity_id).fillna(0)
        data['event_date'] = pd.to_datetime(data['event_date'])
        data = data.set_index('event_date').sort_index().cumsum()
        data.columns = ['Positive', 'Negative']
        fig, ax = plt.subplots(figsize=(8, 4))
        if data.empty:
            ax.text(.5, .5, 'No performance events available',
                    transform=ax.transAxes, ha='center', va='center')
        else:
            data.plot(ax=ax, color=['#16845b', '#c2413b'])
        self.set_axis_styling(ax, bordercolor='black', fontcolor='black')
        ax.set(title='Cumulative Performance Events', xlabel='Date',
               ylabel='Cumulative event count')
        fig.tight_layout()


class BarChart(MatplotlibViz):
    predictor = load_model()

    def visualization(self, entity_id, model):
        data = model.model_data(entity_id).dropna()
        fig, ax = plt.subplots(figsize=(8, 4))
        if data.empty:
            ax.text(.5, .5, 'No data available for prediction',
                    transform=ax.transAxes, ha='center', va='center')
        else:
            probabilities = self.predictor.predict_proba(data)[:, 1]
            pred = float(probabilities.mean() if model.name == 'team'
                         else probabilities[0])
            ax.barh([''], [pred])
            ax.patches[0].set_facecolor(plt.get_cmap('RdYlGn_r')(pred))
            ax.text(.5, .78, f'{pred:.1%}', transform=ax.transAxes,
                    ha='center', va='center', fontsize=18, fontweight='bold')
        ax.set_xlim(0, 1)
        ax.set_title('Predicted Recruitment Risk', fontsize=20)
        ax.xaxis.set_major_formatter(PercentFormatter(1))
        self.set_axis_styling(ax, bordercolor='black', fontcolor='black')
        fig.tight_layout()


class Visualizations(CombinedComponent):
    children = [LineChart(), BarChart()]
    outer_div_type = Div(cls='grid')


class NotesTable(DataTable):
    def component_data(self, entity_id, model):
        return model.notes(entity_id).rename(columns={'note_date': 'Date', 'note': 'Note'})


class DashboardFilters(FormGroup):
    id = 'top-filters'
    action = '/update_data'
    method = 'POST'
    children = [
        Radio(values=['Employee', 'Team'], name='profile_type',
              hx_get='/update_dropdown', hx_target='#selector'),
        ReportDropdown(id='selector', name='user-selection'),
    ]


class Report(CombinedComponent):
    children = [Header(), DashboardFilters(), Visualizations(), NotesTable()]


app = FastHTML(hdrs=(Style((project_root / 'assets' / 'report.css').read_text()),))
report = Report()


def render_report(entity_id, model: QueryBase):
    try:
        entity_id = int(entity_id)
    except (TypeError, ValueError):
        raise HTTPException(404, 'Invalid entity ID')
    if not model.username(entity_id):
        raise HTTPException(404, 'Entity not found')
    return report(str(entity_id), model)


@app.get('/')
def index():
    model = Employee()
    if model.username(1):
        return render_report(1, model)
    names = model.names()
    if not names:
        raise HTTPException(404, 'No employees available')
    return render_report(names[0][1], model)


@app.get('/employee/{id}')
def employee(id: str):
    return render_report(id, Employee())


@app.get('/team/{id}')
def team(id: str):
    return render_report(id, Team())


@app.get('/update_dropdown')
def update_dropdown(profile_type: str):
    models = {'Employee': Employee, 'Team': Team}
    if profile_type not in models:
        raise HTTPException(400, 'Invalid profile type')
    dropdown = DashboardFilters.children[1]
    model = models[profile_type]()
    # HTMX replaces the target's inner HTML; avoid nesting a duplicate id.
    return Label(model.name.title(), _for='selector'), dropdown.build_component(None, model)


@app.post('/update_data')
async def update_data(r: Request):
    data = await r.form()
    profile = data.get('profile_type')
    if profile not in ('Employee', 'Team'):
        raise HTTPException(400, 'Invalid profile type')
    try:
        entity_id = int(data.get('user-selection'))
    except (TypeError, ValueError):
        raise HTTPException(400, 'Invalid entity ID')
    return RedirectResponse(f'/{profile.lower()}/{entity_id}', status_code=303)


if __name__ == '__main__':
    serve()
