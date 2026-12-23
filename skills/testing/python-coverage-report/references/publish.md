# Publish

## GitHub Actions

Workflows that already join the coverage (a `coverage` job that runs `coverage_report.py`): use them and skip this section.

Each type runs in its own job and uploads its data. A last job joins them:

```yaml
  # Last step of each test job; the type is "unit" here
      - uses: actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9 # v7.0.2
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
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          persist-credentials: false
          fetch-depth: 0 # Changed lines need the main branch
      - uses: actions/setup-python@6d4fd22b20465ccc0f7354476588e8df7c9ca0e0 # v7.1.0
        with:
          python-version: "3.12"
      - run: pip install coverage diff-cover
      - uses: actions/download-artifact@9000827ccba6bdab643e8b6fd33ac0654aef8333 # v8.0.2
        with:
          pattern: coverage-*
          merge-multiple: true
      - run: python tests/coverage_report.py --strict --html htmlcov --markdown "$GITHUB_STEP_SUMMARY"
      - uses: actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9 # v7.0.2
        if: always()
        with:
          name: html-report
          path: htmlcov
```

- Actions pinned by commit; look up the current one of each.
- The summary of the run needs no extra permissions. A comment in each pull request needs `pull-requests: write`: only if the user asks.
- The HTML contains the source code. Never publish it on a public site for a private project.
- Another CI system: same steps, saving `.coverage.<type>` between jobs.

## SonarQube

Only if the project already has it. `sonar-project.properties` with another path: use that one. Generate the file before the scanner runs:

```bash
python tests/coverage_report.py --xml reports/coverage.xml
```

```properties
sonar.sources=src
sonar.tests=tests
sonar.python.version=3.12
sonar.python.coverage.reportPaths=reports/coverage.xml
```

- Paths are relative to the project, so the scanner also finds them inside a container.
- Sonar receives the combined figure and cannot see the types. Keep the check per type in the pipeline.
- Files that the report leaves out for a stated reason count as uncovered in Sonar: repeat them in `sonar.coverage.exclusions`.
- Never write the token in a file; it comes from an environment variable or a secret.

Codecov or another service already configured: send the same XML, and keep the check per type.
