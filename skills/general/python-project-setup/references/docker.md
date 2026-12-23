# Docker

Templates: [../assets/Dockerfile](../assets/Dockerfile) and [../assets/dockerignore](../assets/dockerignore), saved as `.dockerignore`. Change the package, the Python version and the command.

- Two stages: `uv` and the build tools stay out of the final image.
- Same Python version as `.python-version`, and the version of `uv` pinned.
- `--no-editable`: the package is installed inside the environment and `src/` is not copied to the final image.
- A user without permissions, by number if the platform requires it (`USER 1000`).
- Secrets only when starting (`--env-file`, or the platform). Never in `ENV`, `ARG` or `COPY`: they stay in the layers. Private index while building: `RUN --mount=type=secret`.
- `.dockerignore` excludes everything and allows what is needed: a new file does not enter by accident.
- Command as a list, so that the process receives the stop signal.
- System libraries: only those that a dependency asks for, in the final stage, without recommended packages and deleting the lists.
- Migrations are a separate step of the deployment, never part of the start command.
- Services for development (database, queue): `compose.yaml` with the same version as production, only if the project uses them.

```bash
docker build -t shop .
docker run --rm shop                     # Must stop: settings are missing
docker run --rm --entrypoint id shop -un # Must not be root
docker run --rm --env-file .env -p 8000:8000 shop
```
