# Mission Control

Mission Control is the Next.js operator interface for Stigmergic tasks and benchmarks.

The default Compose stack publishes it at [http://localhost:9321](http://localhost:9321).

## Main views

| View | Data |
|:---|:---|
| Home | One composer: objective, attachments, runtime, send |
| Task overview | Status, phase, process summary, and final result |
| Execution graph | Classic rounds, role turns, and control-unit narration |
| Logs | Daemon logs and agent traces |
| Blackboard | Durable board entries, references, and debate threads |
| Mission | Live board, role activity, events, and convergence |
| Agents | One card per execution node; a detail page with Overview, Skills, and Toolsets tabs |
| Settings | Models, roles, runtime limits, blackboard, browser workspace, and system facts |
| Task header | Uploaded files, extracted-text previews, and original downloads |
| Artifacts | Agent-created task outputs and immutable version downloads |
| Infrastructure | Agent health and optional Beszel telemetry |
| Datasets | Immutable source files, mappings, versions, and item previews |
| Tests | Versioned runtime arms, scorers, and execution settings |
| Runs | Attempt provenance, paired statistics, diagnostics, and human review |
| Baselines | Immutable regression rules and saved gate results |
| Runtime qualifications | Runtime contracts, evidence, scheduler capacity, and worker health |

The task composer exposes Classic, Patchboard, and Stigmergic workspace when the daemon reports compatible contracts.

## Readiness

The landing page requests `/api/readiness`. This route proxies the daemon `/readiness` endpoint.

Mission Control disables task submission until each required service passes its check. A failed check shows the daemon repair command.

## Data flow

```mermaid
flowchart LR
    B["Browser"] --> N["Next.js routes"]
    N --> D["Daemon REST API"]
    N --> E["Daemon event stream"]
    N --> R["Redis live projections"]
    N --> Z["Optional Beszel API"]
```

Server routes keep daemon and Redis credentials out of browser JavaScript.

The task stream hydrates saved REST data before it applies live events. It reconnects with an event cursor after a temporary interruption.

## Access control

Set `BMAS_DASHBOARD_KEY` to protect every page and proxy route. The starter command creates this value.

The browser uses HTTP Basic authentication. Enter any username and the dashboard key as the password.

The `/api/health` route stays public for container and load-balancer checks. It returns only a fixed status value.

Use HTTPS whenever a browser connects outside the local computer. HTTP Basic sends a reusable credential with each request.

Mission Control sends `BMAS_API_KEY` only from server routes to daemon mutation routes.

Mission Control sends `BMAS_EXECUTE_KEY` only from server routes to agent inventory and session proxies.

Mission Control stores initial attachments before it admits a task to the execution queue. A rejected attachment prevents the task from starting.

## Server environment

| Variable | Purpose |
|:---|:---|
| `BMAS_DAEMON_URL` | Selects the internal daemon base URL. |
| `BMAS_CONFIG` | Selects the server-side YAML path. The default is `/etc/bmas/bmas.yaml`. |
| `BMAS_REDIS_URL` | Selects the internal Redis URL. |
| `REDIS_PASSWORD` | Supports a generated Redis URL outside Compose. |
| `BMAS_API_KEY` | Authenticates daemon mutations. |
| `BMAS_EXECUTE_KEY` | Authenticates agent capability, inventory, and session requests. |
| `BMAS_DASHBOARD_KEY` | Protects browser and proxy access. |
| `BESZEL_EMAIL` | Authenticates optional Beszel requests. |
| `BESZEL_PASSWORD` | Authenticates optional Beszel requests. |
| `ALLOWED_DEV_ORIGINS` | Allows named LAN origins during Next.js development. |

Docker Compose sets the internal URLs. Do not put them in a normal starter `.env`.

Docker Compose mounts `bmas.yaml` at `/etc/bmas/bmas.yaml`. Local tools can set `BMAS_CONFIG` to another reviewed file.

## API route groups

| Route group | Purpose |
|:---|:---|
| `/api/health` | Returns a public, fixed process health result. |
| `/api/readiness` | Proxies actionable stack readiness. |
| `/api/capabilities` | Proxies the daemon runtime contract. |
| `/api/submit` | Submits a classic task. |
| `/api/tasks/*` | Reads task state, board data, files, artifacts, costs, logs, and traces. |
| `/api/stream/*` | Proxies task and system event streams. |
| `/api/hitl` | Sends pause, resume, abort, and operator directives. |
| `/api/profiles` | Lists the active Hermes profile for each configured agent. |
| `/api/skills` | Reads the active profile's Hermes skills. |
| `/api/toolsets` | Reads enabled and configured Hermes toolsets. |
| `/api/settings/*` | Reads and changes session settings: routing, role registry, and classic runtime limits. |
| `/api/datasets/*` | Imports and reads immutable benchmark datasets. |
| `/api/benchmarks/*` | Proxies benchmark authoring, execution, analysis, and review. |
| `/api/telemetry` | Proxies optional Beszel telemetry. |

Each daemon response crosses a server route before a client component uses it.

## Technology

| Part | Version |
|:---|:---|
| Next.js App Router | 16.5.0 |
| React | 19.3.1 |
| TypeScript | 7.0.x |
| Vitest | 5.1.x |
| Playwright | 1.65.x |

The production Dockerfile uses Node.js 26 on Debian 13 (trixie-slim).

## Development

Prepare the repository environment first.

```bash
../scripts/bmas setup-dev
```

Run Mission Control through the complete development stack:

```bash
../scripts/bmas dev
```

Run component checks directly:

```bash
npm run lint
npx tsc --noEmit
npm run test:run
npm run build
npm run test:e2e
```

Use `npm ci` when the lockfile changes or the dependency directory is absent.

## Design rules

The design tokens live in `src/app/globals.css`. View-specific styles live in `src/app/views.css`.

Use server components by default. Add `"use client"` only for state, effects, or browser APIs.

Each data view must show loading, empty, active, error, and unavailable states when those states apply.

Read the [Design System](../docs/design/DESIGN.md) before you add a reusable visual pattern.

## Tests

Route tests mock the daemon boundary. Contract tests reject malformed capability, event, and readiness responses.

Playwright tests mock the same browser API boundary. They verify runtime capacity, analysis, immutable review, and priority submission flows.

The complete repository test command also runs a production Next.js build.

```bash
../scripts/bmas test
```

## Classic specification preview

Select **Classic native · test only** in the task composer or a benchmark arm.
Both surfaces render `ClassicSpecEditor` and use `/api/classic/spec`.
The proxy sends GET requests to `/classic/spec/schema` and POST requests to `/classic/spec/compile`.
The daemon requires the operator key for both routes when the deployment sets one.

The published JSON Schema includes an `x-editor` extension.
It supplies six intent groups, control types, profile choices, defaults, safe ranges, and deployment caps.
Fidelity and effort remain separate controls.
The beginner path requires no JSON.
The advanced view accepts all task choices, including routing, role endpoints, and seed.
The server supplies the deployment snapshot and rejects client deployment replacements.

The preview shows the specification digest, both profile differences, cost and latency estimates, provider limits, required roles, and seed support.
It also shows every cap, adjustment, warning, and immutable effective value.
An expandable definition list exposes the complete record without raw JSON.
Each input change invalidates the review and the previous preview.
The editor ignores obsolete responses and places validation errors beside the responsible control.

The native pair remains test only.
The editor permits preview review but blocks public task admission and benchmark publication for this pair.
Ordinary endpoint edits affect new runs only.
The preview creates no run, artifact, or provider call.
