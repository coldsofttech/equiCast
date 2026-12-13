# Desktop testing

How the `equicast-desktop` tests are organized, how to run them, and how CI runs them. There are two
suites: pytest for the Python host and build scripts, and Vitest for the front end.

## Where tests live

```text
packages/desktop/tests/unit/          fast tests of the host and build scripts, run by default
packages/desktop/tests/integration/   the real command and window
src/equicast_desktop/ui/src/          front end tests, beside the sources as <name>.test.js(x)
```

## Running

Run only what your change touches.

### Python

From `packages/desktop`:

```bash
uv run pytest tests/unit --no-cov            # unit tests
uv run pytest -m integration tests --no-cov  # integration tests
uv run pytest                                # all unit tests, with coverage
```

Integration tests are left out of the default run. The window tests need Windows and the built front
end (`npm ci && npm run build`), and are skipped otherwise.

### Front end

From `packages/desktop/src/equicast_desktop/ui`:

```bash
npm ci
npm test                             # Vitest, once
npm test -- src/features/auth        # one folder
npm run coverage                     # with coverage
```

Both suites require 80% coverage.

## Test reports

Every pytest run writes a self-contained HTML report to `test-report/desktop.html`, under the folder you run it from, and prints the 25 slowest tests. Sort the report by duration to find the rest. A later run, such as the integration tests, overwrites it.

`npm test` writes `test-report/index.html` in the front end folder, with the time each test took.

CI uploads `pytest-report-desktop-*` artifacts (unit tests on Python 3.14, integration tests on 3.15, the only version they run on) and `vitest-report`.

## Writing tests

- Python: put a test in `unit/` unless it starts real processes or opens the window. Use `tmp_path`
  for files and do not rely on test order.
- Front end: use Testing Library and query by role and label, so tests also check accessibility.
- No test may make a real network call to an outside service.
- Add a test for every bug fix and every new behavior.
- Keep test files at 200 lines or fewer; split by topic instead of growing a file.

## CI

[ci.yml](../../../.github/workflows/ci.yml) runs these jobs on Windows when the desktop package, or
something it depends on, changes:

| Job | Runs |
|---|---|
| `desktop-test` | pytest unit tests on Python 3.14 and 3.15 |
| `desktop-test-npm` | `npm test` |
| `desktop-build-npm` | builds the front end |
| `desktop-int-test` | pytest integration tests on Python 3.15, with that build |
| `desktop-package` | builds the setup, then installs, runs and uninstalls it |

Lint jobs and the release steps are described in [Development](development.md) and
[Packaging](packaging.md).
