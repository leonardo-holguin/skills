# Project and Module Pages

Hand-written Markdown explains what docstrings cannot: purpose, setup, concepts, flows. Keep pages short, task-oriented and linked to the API reference.

## Criteria

### Project pages

| Page | Create when |
| --- | --- |
| `README.md` | Always |
| `docs/index.md` | Always (can mirror README intro) |
| `docs/getting-started.md` | Usage needs more than one step after install |
| `docs/configuration.md` | Environment variables or config files exist |
| `docs/architecture.md` | 3+ layers or packages interact |
| `CONTRIBUTING.md` | Project accepts contributions |
| `CHANGELOG.md` | Project publishes versioned releases |

### Module pages

Create `docs/guides/<module>.md` only if at least one applies:

1. Public subpackage with concepts not visible in docstrings (cross-class flows, lifecycle, invariants).
2. Integrates an external system (API, queue, database).
3. Exposes configuration or extension points (plugins, hooks).
4. Requires a multi-step usage example.

Otherwise docstrings plus the generated API page are enough.

## Writing rules

- Lead with what the reader can do, not background.
- One H1 per page; sentence-case headings.
- Runnable, minimal code examples with imports.
- Link symbols to the API reference: `[Account][demo.bank.Account]` (mkdocstrings cross-reference) or relative page links.
- No content copied from docstrings.
- Relative links only; the strict build must pass.

## Templates

Omit sections that do not apply.

### README.md

```markdown
# <Project>

<One sentence: what it does and for whom.>

## Installation

    uv add <package>

## Usage

<Minimal runnable example.>

## Documentation

<Link to docs site or docs/ folder.>

## License

<License name and link.>
```

### getting-started.md

```markdown
# Getting started

## Requirements
## Installation
## First steps
<Numbered steps ending in a working result.>
## Next steps
<Links to guides and API reference.>
```

### configuration.md

```markdown
# Configuration

| Variable | Required | Default | Description |
| --- | --- | --- | --- |
| `APP_DB_URL` | Yes | - | Database connection URL |
```

### architecture.md

```markdown
# Architecture

## Overview
<Purpose and main components in 3-5 sentences.>
## Components
<One subsection per package: responsibility, key types (linked), dependencies.>
## Data flow
<Main request/processing flow. Mermaid diagram only if the user approved diagrams.>
## Decisions
<Key design decisions and their reasons.>
```

### Module guide

```markdown
# <Module name>

<What problem it solves.>

## Concepts
## Usage
<Multi-step example.>
## Extension points / Integration
## See also
<API reference links.>
```

### CHANGELOG.md

Follow [Keep a Changelog](https://keepachangelog.com/en/1.1.0/): `## [Unreleased]`, then versions with `Added`, `Changed`, `Deprecated`, `Removed`, `Fixed`, `Security`.

## Diagrams (only if approved)

````markdown
```mermaid
flowchart LR
    API --> Service --> Repository --> DB[(Database)]
```
````

Use `flowchart` for components, `sequenceDiagram` for flows, `classDiagram` for type relations. Keep under 15 nodes.
