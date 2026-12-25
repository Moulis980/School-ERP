"""Render the Vue entry point from the Vite build in school/public/campus."""

import json
from pathlib import Path

import frappe

no_cache = 1


def get_context(context: dict) -> None:
	"""Resolve hashed assets independently of the Frappe Desk bundles."""
	context["no_cache"] = 1
	path = Path(frappe.get_app_path("school", "public", "campus", ".vite", "manifest.json"))
	context["entry"] = json.loads(path.read_text())["src/main.ts"] if path.is_file() else None
