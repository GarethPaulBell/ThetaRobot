from __future__ import annotations

from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

from theta_mvp.api.schemas.executive_report import ExecutiveReport
from theta_mvp.audit.run_registry import mark_finalised as registry_mark_finalised

TEMPLATE_DIR = Path(__file__).parent / "templates"
HTML_TEMPLATE = "executive_report.html.jinja2"


def render_html(report: ExecutiveReport | dict) -> str:
    payload = (
        report.model_dump(mode="json")
        if isinstance(report, ExecutiveReport)
        else ExecutiveReport.model_validate(report).model_dump(mode="json")
    )
    environment = Environment(
        loader=FileSystemLoader(str(TEMPLATE_DIR)),
        autoescape=select_autoescape(["html", "xml"]),
    )
    template = environment.get_template(HTML_TEMPLATE)
    return template.render(report=payload)


def export_to_html(report: ExecutiveReport, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(render_html(report), encoding="utf-8")


def mark_finalised(run_id: str, operator_id: str) -> None:
    registry_mark_finalised(run_id, operator_id)
