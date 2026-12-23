"""Exercise the actual Desk entry points with synthetic, permission-scoped lists."""

import json
from datetime import date
from importlib import import_module
from pathlib import Path

import frappe
import pytest

from school.reports import core

REPORTS = Path(__file__).resolve().parents[1] / "school" / "report"
DAY = "2024-02-29"


def run(name: str, **filters: object) -> tuple:
	"""Call the path resolved by Frappe for standard reports."""
	return import_module(f"school.school.report.{name}.{name}").execute(filters)


@pytest.fixture(autouse=True)
def database(monkeypatch: pytest.MonkeyPatch) -> dict:
	"""Simulate get_list over a roster with one partially marked section."""
	students = [
		dict(
			name=s,
			student_name=s,
			admission_no=s,
			roll_no=s,
			admission_date="2024-01-01",
			school_class="C",
			academic_year="Y",
			gender="Female",
			section="A",
			status="Active",
			docstatus=0,
		)
		for s in ("One", "Two", "Three")
	]
	marks = [
		dict(
			name=str(i),
			student=s,
			section="A",
			status=status,
			date=date(2024, 2, d),
			docstatus=ds,
			marked_by="Teacher",
			marked_on=None,
			note="",
		)
		for i, (s, status, d, ds) in enumerate(
			[
				("One", "Late", 28, 1),
				("One", "Half Day", 29, 1),
				("Two", "Absent", 29, 1),
				("Three", "Present", 29, 0),
				("Three", "Leave", 29, 2),
				("Hidden", "Present", 29, 1),
			]
		)
	]
	tables = {
		"Student": students,
		"Student Attendance": marks,
		"Section": [dict(name="A", section_name="Alpha", school_class="C", is_active=1)],
	}

	def match(value: object, rule: object) -> bool:
		if not isinstance(rule, list):
			return value == rule
		op, target = rule
		if op == "!=":
			return value != target
		if op == "in":
			return value in target
		assert op == "between"
		return target[0] <= value <= target[1]

	def get_list(dt: str, fields: list, filters: dict, order_by: str, limit_page_length: int) -> list:
		assert order_by and limit_page_length == 0
		return [
			{k: r[k] for k in fields} for r in tables[dt] if all(match(r[k], v) for k, v in filters.items())
		]

	monkeypatch.setattr(frappe, "get_list", get_list)
	monkeypatch.setattr(frappe, "has_permission", lambda dt, action: action == "read")
	monkeypatch.setattr(core, "nowdate", lambda: DAY)
	return tables


def test_metadata() -> None:
	"""Ensure each standard report is usable from Desk."""
	files = list(REPORTS.glob("*/*.json"))
	assert len(files) == 6
	for path in files:
		doc = json.loads(path.read_text())
		assert doc["report_name"] == doc["name"] and doc["roles"]
		assert doc["name"] in path.with_suffix(".js").read_text()
		columns, rows, _, chart, summary = run(path.stem)
		assert columns and rows and summary
		if chart:
			assert len(chart["data"]["labels"]) == len(chart["data"]["datasets"][0]["values"])


def test_filters() -> None:
	"""Respect roster visibility, exclude drafts and cancellations and allow date filters."""
	assert len(run("student_enrolment_report", academic_year="Y")[1]) == 3
	assert not run("student_enrolment_report", section="B")[1]
	assert [r["status"] for r in run("daily_attendance_report")[1]] == ["Half Day", "Absent"]
	assert len(run("daily_attendance_report", status="Absent")[1]) == 1
	assert not run("daily_attendance_report", student="Hidden")[1]


def test_weighting() -> None:
	"""Keep month, summary, and threshold reports consistent."""
	cols, rows, _, _, summary = run("monthly_attendance_register", year=2024, month="2")
	assert len([c for c in cols if c["fieldname"].startswith("day_")]) == 29
	assert rows[0]["day_29"] == "HD" and rows[0]["attendance_pct"] == 75
	assert rows[2]["attendance_pct"] is None and summary[-1]["value"] == 50
	assert run("student_attendance_summary")[1][0]["attendance_pct"] == 75
	assert [r["student"] for r in run("low_attendance_report")[1]] == ["Two"]
	assert not run("low_attendance_report", attendance_percentage_threshold=0)[1]


def test_unmarked(database: dict) -> None:
	"""Distinguish partial sections and exclude students admitted later."""
	partial = run("unmarked_attendance_report")[1][0]
	assert partial["missing"] == 1 and partial["status"] == "Partial"
	database["Student"][2]["admission_date"] = "2024-03-01"
	assert not run("unmarked_attendance_report")[1]
	assert run("unmarked_attendance_report", from_date="2024-02-27")[1][0]["missing"] == 2


def test_invalid_filters() -> None:
	"""Reject invalid ranges, thresholds and injected filter operators."""
	for name, filters in [
		("daily_attendance_report", dict(from_date=DAY, to_date="2024-02-01")),
		("monthly_attendance_register", dict(month=13)),
		("low_attendance_report", dict(attendance_percentage_threshold=101)),
		("student_enrolment_report", dict(student=["!=", "x"])),
	]:
		with pytest.raises(frappe.ValidationError):
			run(name, **filters)


def test_denied(monkeypatch: pytest.MonkeyPatch) -> None:
	"""Enforce attendance permissions independently of Student access."""
	monkeypatch.setattr(frappe, "has_permission", lambda dt, action: dt == "Student")
	with pytest.raises(frappe.PermissionError):
		run("student_attendance_summary")
