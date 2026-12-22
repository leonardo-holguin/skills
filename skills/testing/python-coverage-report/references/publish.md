# Publish

## GitHub Actions

Each type runs in its own job and uploads its data. A last job joins them:

```yaml
  # Last step of each test job; the type is "unit" here
      - uses: actions/upload-artifact@v7
        if: always()
        with:
          name: coverage-unit
          path: .coverage.unit
          include-hidden-files: true # Without it, nothing is uploaded

  coverage:
    needs: [unit, integration, contract]
    if: always()
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
        with:
          fetch-depth: 0 # Changed lines need the main branch
      - uses: actions/setup-python@v7
        with:
          python-version: "3.12"
      - run: pip install coverage diff-cover
      - uses: actions/download-artifact@v8
        with:
          pattern: coverage-*
          merge-multiple: true
      - run: python tests/coverage_report.py --strict --html htmlcov --markdown "$GITHUB_STEP_SUMMARY"
      - uses: actions/upload-artifact@v7
        if: always()
        with:
          name: html-report
          path: htmlcov
```

- Follow the project's policy for pinning actions.
- The summary of the run needs no extra permissions. A comment in each pull request needs `pull-requests: write`: only if the user asks.
- The HTML contains the source code. Never publish it on a public site for a private project.
- Another CI system: same steps, saving `.coverage.<type>` between jobs.

## SonarQube

Only if the project already has it. Generate the file before the scanner runs:

```bash
python tests/coverage_report.py --xml coverage.xml
```

```properties
sonar.sources=src
sonar.tests=tests
sonar.python.version=3.12
sonar.python.coverage.reportPaths=coverage.xml
```

- Paths are relative to the project, so the scanner also finds them inside a container.
- Sonar receives the combined figure and cannot see the types. Keep the check per type in the pipeline.
- Files that the report leaves out for a stated reason count as uncovered in Sonar: repeat them in `sonar.coverage.exclusions`.
- Never write the token in a file; it comes from an environment variable or a secret.

Codecov or another service already configured: send the same XML, and keep the check per type.
