# School ERP

School administration for Frappe and ERPNext v16. See the [campus setup and working demo](docs/CAMPUS.md) for the existing bench upgrade, role assignments, linked families and test workflow. See also [fees](docs/FEE_MANAGEMENT.md), [stationery](docs/STATIONERY.md) and [portals](docs/PORTAL.md).

## Install on a new development site

Start with a v16 bench that already has ERPNext installed on the site. Skip the get-app and install-app steps for an existing School installation. Follow the upgrade instructions above instead.

```bash
cd ~/frappe3-bench
bench get-app --branch feature/school-campus-operations school https://github.com/Moulis980/School-ERP.git
bench --site schoolerp.local install-app school
bench --site schoolerp.local migrate
(cd apps/school/frontend && npm ci && npm run build)
bench build --app school
bench --site schoolerp.local execute school.campus.check.verify
```

### Contributing

This app uses `pre-commit` for code formatting and linting. Please [install pre-commit](https://pre-commit.com/#installation) and enable it for this repository:

```bash
cd apps/school
pre-commit install
```

Pre-commit is configured to use the following tools for checking and formatting your code:

- ruff
- eslint
- prettier
- pyupgrade

### License

mit
