"""School reports over the current roster and permission-filtered attendance."""

from calendar import monthrange
from collections import Counter, defaultdict
from datetime import date, timedelta
from math import isfinite

import frappe
from frappe import _
from frappe.utils import getdate, nowdate

STATUSES = {"Present": "P", "Absent": "A", "Leave": "L", "Late": "LT", "Half Day": "HD"}
COLORS = ["Green", "Red", "Blue", "Orange", "Yellow"]
LINKS = {
	"student": "Student",
	"school_class": "School Class",
	"section": "Section",
	"academic_year": "Academic Year",
	"marked_by": "User",
	"attendance_id": "Student Attendance",
}
TYPES = {
	"date": "Date",
	"admission_date": "Date",
	"marked_on": "Datetime",
	"first_date": "Date",
	"last_date": "Date",
	"attendance_pct": "Percent",
	"threshold": "Percent",
	"shortfall": "Percent",
	**dict.fromkeys(
		"present absent late leave half_day total_marked total_days missing expected".split(), "Int"
	),
}
IDENTITY = "student student_name admission_no school_class section"
LABELS = {
	"attendance_pct": "Attendance %",
	"total_days": "Marked Days",
	"threshold": "Threshold %",
	"shortfall": "Shortfall (pp)",
	"attendance_id": "Attendance ID",
	"section_title": "Section Name",
}


def columns(names: str) -> list:
	"""Build the Desk columns from report field names."""
	result = []
	for key in names.split():
		label = LABELS.get(key, key.replace("_", " ").title())
		col = dict(fieldname=key, label=_(label), fieldtype=TYPES.get(key, "Data"), width=125)
		if key in LINKS:
			col.update(fieldtype="Link", options=LINKS[key], width=155)
		if key in ("note", "student_name", "marked_on"):
			col["width"] = 185
		result.append(col)
	return result


def metric(label: str, value: float, color: str = "Blue") -> dict:
	"""Return a Frappe report summary indicator."""
	return dict(label=_(label), value=value, indicator=color, datatype="Percent" if "%" in label else "Int")


def chart(counts: dict, title: str, kind: str = "bar") -> dict | None:
	"""Skip empty charts."""
	if not sum(counts.values()):
		return None
	return {
		"type": kind,
		"data": {"labels": list(counts), "datasets": [{"name": _(title), "values": list(counts.values())}]},
	}


def period(kind: str, filters: dict) -> tuple[date, date]:
	"""Resolve inclusive bounds with site-local dates."""
	today = getdate(nowdate())
	try:
		if kind == "monthly":
			month = int(filters.get("month", today.month))
			year = int(filters.get("year", today.year))
			return date(year, month, 1), date(year, month, monthrange(year, month)[1])
		default = today.replace(day=1) if kind in ("summary", "low") else today
		start = getdate(filters.get("from_date") or filters.get("to_date") or default)
		end = getdate(filters.get("to_date") or filters.get("from_date") or today)
	except (ValueError, TypeError, OverflowError):
		frappe.throw(_("Enter a valid date or month and year."))
	if not start or not end or not 0 <= (end - start).days <= 365:
		frappe.throw(_("Select an ordered date range of at most 366 days."))
	return start, end


def percentage(counts: dict) -> float | None:
	"""Calculate a weighted percentage over submitted marks."""
	total = sum(counts.values())
	if total:
		return 100 * (counts["Present"] + counts["Late"] + counts["Half Day"] / 2) / total
	return None


def rows(doctype: str, fields: str, filters: dict, order: str) -> list:
	"""Apply Frappe read permissions and permission query conditions to each data source."""
	if not frappe.has_permission(doctype, "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return frappe.get_list(
		doctype, fields=fields.split(), filters=filters, order_by=order, limit_page_length=0
	)


def build(kind: str, filters: dict | None = None) -> dict:
	"""Return the data contract also used by the school's existing Python callers."""
	f = filters or {}
	if any(isinstance(v, (list, dict, tuple)) for v in f.values()):
		frappe.throw(_("Use a single value per report filter."))
	query = {key: f[key] for key in ("academic_year", "school_class", "section") if f.get(key)}
	if f.get("student"):
		query["name"] = f["student"]
	if kind != "daily":
		query.update(status="Active", docstatus=["!=", 2])
	fields = "name student_name admission_no school_class section roll_no admission_date"
	if kind == "enrolment":
		fields += " gender academic_year status"
	students = rows("Student", fields, query, "school_class asc, section asc, roll_no asc, name asc")
	roster = {s["name"]: dict(s, student=s["name"]) for s in students}
	if kind == "enrolment":
		counts = Counter(s["school_class"] or _("Unassigned") for s in students)
		return dict(
			columns=columns(IDENTITY + " roll_no gender academic_year admission_date status"),
			data=list(roster.values()),
			summary=[metric("Total Enrolled", len(students))],
			chart=chart(counts, "Students"),
		)

	start, end = period(kind, f)
	conditions = {"docstatus": 1, "date": ["between", [start, end]]}
	if f.get("section"):
		conditions["section"] = f["section"]
	if kind == "daily" and f.get("status"):
		if f["status"] not in STATUSES:
			frappe.throw(_("Invalid attendance status."))
		conditions["status"] = f["status"]
	fields = "student date status section"
	if kind == "daily":
		fields += " name marked_by marked_on note"
	marks = []
	ids = list(roster)
	for offset in range(0, len(ids), 1000):
		conditions["student"] = ["in", ids[offset : offset + 1000]]
		marks.extend(rows("Student Attendance", fields, conditions, "date asc, student asc"))
	if kind == "daily":
		data = [dict(roster[m["student"]], **m, attendance_id=m["name"]) for m in marks]
		data.sort(key=lambda r: (r["date"], r["student"]))
		return dict(
			columns=columns("date " + IDENTITY + " status marked_by marked_on note attendance_id"),
			data=data,
			**totals(Counter(m["status"] for m in marks)),
		)
	if kind == "unmarked":
		return unmarked(students, marks, start, end)
	return aggregate(kind, f, roster, marks, end)


def totals(counts: Counter) -> dict:
	"""Use the same denominator for student rows and overall summaries."""
	summary = [metric(s, counts[s], color) for s, color in zip(STATUSES, COLORS, strict=True)]
	summary.append(metric("Total Records", sum(counts.values())))
	if counts:
		summary.append(metric("Overall Attendance %", round(percentage(counts), 2), "Green"))
	return dict(summary=summary, chart=chart({_(s): counts[s] for s in STATUSES}, "Records", "donut"))


def aggregate(kind: str, f: dict, roster: dict, marks: list, end: date) -> dict:
	"""Generate one row per student, with optional calendar or threshold."""
	monthly = kind == "monthly"
	low = kind == "low"
	try:
		threshold = float(f.get("attendance_percentage_threshold", 75)) if low else 75
	except (ValueError, TypeError):
		frappe.throw(_("Enter a numeric threshold."))
	if not isfinite(threshold) or not 0 <= threshold <= 100:
		frappe.throw(_("Threshold must be between 0 and 100."))
	by_student = defaultdict(list)
	for mark in marks:
		by_student[mark["student"]].append(mark)
	cols = columns(IDENTITY + " roll_no")
	if monthly:
		cols.extend(
			dict(label=str(d), fieldname=f"day_{d}", fieldtype="Data", width=46)
			for d in range(1, end.day + 1)
		)
	cols.extend(columns("present absent leave late half_day attendance_pct"))
	cols.extend(columns("total_days" if monthly else "total_marked first_date last_date"))
	data = []
	for student, row in roster.items():
		records = by_student[student]
		counts = Counter(m["status"] for m in records)
		pct = percentage(counts)
		if low and (pct is None or pct >= threshold):
			continue
		row.update({s.lower().replace(" ", "_"): counts[s] for s in STATUSES})
		row.update(
			total_marked=len(records),
			total_days=len(records),
			attendance_pct=round(pct, 2) if pct is not None else None,
		)
		if records:
			row.update(first_date=records[0]["date"], last_date=records[-1]["date"])
		if monthly:
			for m in records:
				row[f"day_{getdate(m['date']).day}"] = STATUSES[m["status"]]
		if low:
			row.update(threshold=threshold, shortfall=round(threshold - pct, 2))
		data.append(row)
	if low:
		data.sort(key=lambda r: r["attendance_pct"])
		cols.extend(columns("threshold shortfall"))
		return dict(
			columns=cols,
			data=data,
			summary=[metric("Students Below Threshold", len(data), "Red"), metric("Threshold %", threshold)],
			chart=chart({r["student"]: r["attendance_pct"] for r in data[:10]}, "Attendance %"),
		)
	result = totals(Counter(m["status"] for m in marks))
	result["summary"].insert(0, metric("Total Students", len(data)))
	if monthly:
		result["message"] = _("P Present · A Absent · L Leave · LT Late · HD Half Day · Blank means unmarked")
	return dict(columns=cols, data=data, **result)


def unmarked(students: list, marks: list, start: date, end: date) -> dict:
	"""Count missing submissions, including partially marked sections."""
	groups = defaultdict(list)
	for student in students:
		if student["section"]:
			groups[student["section"]].append(student)
	sections = rows(
		"Section", "name section_name school_class", {"is_active": 1}, "school_class asc, section_name asc"
	)
	marked = {(m["student"], m["section"], getdate(m["date"])) for m in marks}
	data = []
	for section in sections:
		key = section["name"]
		if key not in groups:
			continue
		for offset in range((end - start).days + 1):
			day = start + timedelta(days=offset)
			eligible = [
				s for s in groups[key] if not s["admission_date"] or getdate(s["admission_date"]) <= day
			]
			missing = sum((s["name"], key, day) not in marked for s in eligible)
			if missing:
				data.append(
					dict(
						date=day.isoformat(),
						section=key,
						section_title=section["section_name"],
						school_class=section["school_class"],
						expected=len(eligible),
						total_marked=len(eligible) - missing,
						missing=missing,
						status=_("Unmarked") if missing == len(eligible) else _("Partial"),
					)
				)
	counts = Counter()
	for row in data:
		counts[row["section"]] += row["missing"]
	return dict(
		columns=columns("date school_class section section_title expected total_marked missing status"),
		data=data,
		summary=[
			metric("Incomplete Section Days", len(data), "Red"),
			metric("Missing Marks", sum(counts.values()), "Orange"),
		],
		chart=chart(counts, "Missing Marks"),
	)
