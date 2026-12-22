# SonarQube in GitHub Actions

Only if `sonar-project.properties` exists.

- **A server on `localhost` or in a private network is not reachable from GitHub's runners.** Options: a self-hosted runner in that network (never in a public repository), SonarQube Cloud, or launching the analysis by hand. Ask; do not add a job that cannot work.
- The user creates the secret `SONAR_TOKEN` and the variable `SONAR_HOST_URL`.
- Pull requests from forks have no secrets: the job is skipped, so it stays out of `needs` of `ci-ok`.
- Free editions of the server analyze only the main branch: run it only on `main`.

```yaml
  sonar:
    needs: test
    if: github.ref == 'refs/heads/main'
    runs-on: ubuntu-latest
    timeout-minutes: 15
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          persist-credentials: false
          fetch-depth: 0 # Authors and new code
      - uses: astral-sh/setup-uv@36300bab3f61b84e19f32b6bd26b7897f3c7e951 # v10.4.2
      - run: uv sync --locked
      - uses: actions/download-artifact@9000827ccba6bdab643e8b6fd33ac0654aef8333 # v8.0.2
        with:
          pattern: data-*
          merge-multiple: true
      - run: uv run python tests/coverage_report.py --xml reports/coverage.xml
      - run: uv run ruff check src --output-format json --output-file reports/ruff.json --exit-zero
      - uses: SonarSource/sonarqube-scan-action@df8fcbf68e4d0aa897a60b23717c13dec6bfe079 # v9.0.0
        env:
          SONAR_TOKEN: ${{ secrets.SONAR_TOKEN }}
          SONAR_HOST_URL: ${{ vars.SONAR_HOST_URL }}
```

- Each test command writes `--junitxml=reports/junit-<type>.xml`; the `test` job already uploads those files.
- `coverage_report.py` ends with 1 if a type fails its minimum. Here that also stops the analysis: correct the coverage first.
