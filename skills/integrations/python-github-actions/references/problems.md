# Problems in GitHub Actions

| Symptom in GitHub Actions | Usual cause |
| --- | --- |
| `No module named <package>` only in end-to-end or terminal tests | The application starts in another process and the package is not installed. `pythonpath` of `pytest` does not reach it: install the project, or set `PYTHONPATH` in the command |
| `No module named pytest`, or the group disappears | `uv run` synchronized again: `UV_NO_SYNC: "1"` |
| `cannot read origin/main` or unknown revision | Partial history: `fetch-depth: 0` in that job |
| Coverage empty in the final job | Hidden files not uploaded: `include-hidden-files: true` |
| Passes on Windows, fails on Linux | Capital letters in names, `\` in paths, line endings |
| Fails only with other tests | Shared data or order. Never retry automatically |
| Docker: `toomanyrequests` | Limit of anonymous downloads: sign in with a secret, or keep images in the registry of the organization |
| A new workflow with `workflow_dispatch` does not appear | It is not on the default branch, or GitHub has not registered it: change the file and push again |
| `ci-ok` does not finish | A job without `timeout-minutes` |

## Slow

1. Look at the duration of each job; the longest decides.
2. Installation: cache of the package manager, and only the group of the type.
3. Tests: `--durations=10`. Correct the slow ones before dividing.
4. Move to `slow.yml` only what is not essential, and tell the user what is no longer checked on each change.

Goal: an answer in less than 10 minutes.
