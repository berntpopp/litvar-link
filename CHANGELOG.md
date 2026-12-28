# Changelog

All notable changes to litvar-link are documented in this file. The format
follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the
project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [6.4.4] - 2026-12-28

### Changed

- Migrate `docker/docker-compose.npm.yml` and `container-release.json` to GeneFoundry Deploy
  Contract Standard v1: single standalone deployed Compose file (C1), literal project name
  `litvar-link` (C2), fleet-wide `${GF_IMAGE:-${LITVAR_LINK_IMAGE}}` image reference (C3), and
  removal of the unused single-service internal network (C6).

## [6.4.3] - 2026-12-23

### Security

- Removed the `orjson` dependency (known advisory, no fixed release). JSON logs now use the
  standard library encoder.
- HTTP mode no longer logs `httpx` request lines: at INFO they contained the full LitVar2 URL,
  i.e. the queried rsID, gene or variant.

### Fixed

- A 401, 403 or other refusal by LitVar2 is reported as `upstream_unavailable`, not as
  `invalid_input` with the advice to rewrite the query.
- `Retry-After` sent as an HTTP date no longer turns a rate limit into a retried generic error.
- `has_more` counts the rows LitVar2 returned, so one unparsable row cannot hide further matches.
- `/api/health` reports the service uptime (it was the duration of the health check itself), and
  HTTP error responses count against `success_rate`.

### Changed

- `search_gene_variants` shapes only the requested page instead of every variant of the gene.
- Refreshed the dependency lock and the pinned CodeQL action.

## [6.4.2] - 2026-12-03

### Fixed

- Hardened `TokenBucketRateLimiter` with `time.monotonic()` and O(1) FIFO slot reservation so
  concurrent callers serialize without double-sleeping, and acquired a rate-limit token on each
  retry attempt in `LitVar2Client`.
- Shared the lifespan-owned `VariantService` singleton on `app.state` across REST dependencies
  and the mounted MCP facade (with concurrency and singleton hardening tests).

### Changed

- Removed unused runtime dependencies (`asgi-correlation-id`, `prometheus-client`) from
  `pyproject.toml` and `uv.lock`.
- Updated `docker/Dockerfile` `python:3.14-slim` base image digest and removed `user: root` from
  `docker/docker-compose.dev.yml`.
- Updated vendored conformance checks for RFC 3339 UTC-Z provenance timestamps and Origin
  validation (§2.5), and streamlined CI workflows (`make lint-all`, pinned `setup-uv`, security
  job timeouts, removed redundant `docker.yml` and legacy `release.yml`).

## [6.4.1] - 2026-11-26

### Fixed

- The not-found error message of `get_variant_summary` and `get_variant_literature` no longer
  interpolates the caller's `variant_id` (GTS-CORE-TXT-04); it names the parameter and the
  accepted forms in fixed text.
- `_meta.next_commands` of `get_variant_literature` no longer forwards the caller's free-text
  query when it contains control or format characters or exceeds 200 characters
  (GTS-CORE-TXT-04).

## [6.4.0] - 2026-11-26

### Added

- Provenance on every successful result (Response-Envelope Standard v1.2):
  `_meta.data_version` (`live`: LitVar2 is queried live and reports no release) and
  `_meta.retrieved_at` (UTC time of the upstream fetch; a cached result keeps the time of the
  fetch that filled the cache entry).
- The vendored envelope JSON Schema (genefoundry-envelope v1.2.0) validates every data tool's
  result in the test suite.

### Changed

- `_meta.source` is `litvar` (was the server name `litvar-link`): it names the data.

## [6.3.2] - 2026-11-22

### Fixed

- `/api/health`, the OpenAPI app version, the root `/` info and the default
  `User-Agent` reported a hardcoded `0.1.0`; they now use the installed package
  version (`litvar_link.__version__`). A guard test fails if a version literal
  returns (#176).

## [6.3.1] - 2026-11-21

### Fixed

- `get_variant_literature`, `get_variant_summary` and `search_genetic_variants` send a
  transcript HGVS with its version kept (`NM_004004.6:c.35del`). LitVar2 matches such
  input only as a stored versioned synonym; stripping the version (added in 6.0.11 for
  #134) turned every one of these into a false `not_found` (#174).
- A transcript HGVS that LitVar2 still cannot match now returns `invalid_input` saying
  the HGVS was not mapped (not "no literature"), with a ready `vep_recode_variant` call
  in `_meta.next_commands` to get the rsID.
- ClinVar's name form `NM_004004.6(GJB2):c.35del` has the `(GJB2)` label dropped
  before the query; LitVar2 matches it only without the label.

## [6.3.0] - 2026-11-20

### Changed

- `search_gene_variants` no longer answers an Ensembl, HGNC, NCBI Gene or RefSeq id
  with an empty success. It returns `invalid_input` with `field`, `allowed_values`,
  `hint` and a ready-to-send converter call in `_meta.next_commands`
  (`hgnc_resolve_symbol`, or `hgnc_resolve_gene_by_xref` for NCBI Gene ids). An
  Ensembl transcript id is named as such, with no converter call
  (genefoundry-router #343).
- `get_variant_literature` / `get_variant_summary` given a genomic coordinate
  (`12-25245350-C-T`, `chr12:25245350`) return `invalid_input` saying LitVar2 needs an
  rsID or HGVS, instead of `not_found` naming `search_genetic_variants`, which cannot
  read coordinates either. A bare coordinate is no longer sent to the free-text
  autocomplete. No converter call is attached to a coordinate; an `NC_…:g.` HGVS that
  LitVar2 does not resolve points to `vep_recode_variant`.
- `search_genetic_variants` returns the same `invalid_input` when it finds nothing
  for one of these identifier forms; free text without hits stays an empty page.
- The REST gene route answers such gene ids with 400 instead of an empty list.

## [6.2.1] - 2026-11-19

### Fixed

- An unknown variant in `get_variant_literature` / `get_variant_summary` is now
  `not_found` (was `invalid_input`, which made models rewrite valid ids) (#170).
- `mcp_argument_error` log lines name the failing fields and pydantic error types
  (`fields=limit:int_parsing`), never the value (#170).
- `/api/health/` caches its LitVar2 probe for 5 min, so the 30 s container
  healthcheck no longer calls LitVar2 on every run (#170).

## [6.2.0] - 2026-11-18

### Added

- `get_variant_literature` now names the variant whose PMIDs it lists
  (`resolved_variant`: original query, LitVar id, rsID, gene, name, HGVS and
  `resolved_from`). Free text resolves to the top autocomplete hit; the response
  reports `other_candidates_count` (+ `other_candidates_truncated`) and, when other
  candidates exist, `_meta.next_commands` points to `search_genetic_variants` (#167).

## [6.1.0] - 2026-11-18

### Changed

- Upgrade FastMCP 3.4 → 4.2.2 and MCP SDK 1.x → 2.x; supports the 2026-07-28 sessionless
  protocol era alongside the legacy handshake.
- Not-found reflection guard Layer 3 ported to the SDK 2 request-handler API
  (`get_request_handler`/`add_request_handler`); resource/prompt dispatch failures now raise
  `MCPError(INVALID_PARAMS)` so callers keep JSON-RPC code -32602 with a fixed message.

### Security

- Strip the caller-chosen JSON-RPC method that MCP SDK 2 echoes in METHOD_NOT_FOUND `data`
  (both protocol eras); scrub the SDK 2 `mcp.server.runner` log lines that echo it.

## [6.0.17] - 2026-11-13

### Changed

- Release built with genefoundry-router v0.10.17 reusable workflows (recovery/attestation fixes).
- CI: re-pin the reusable container CI/release workflows to genefoundry-router v0.10.17 (`2cd86e3`), picking up the release recovery-path (v0.10.14), validate-config evidence-predicate (v0.10.16), and recovery attestation / GHCR tag-race / partial-rerun fixes (v0.10.17).

## [6.0.16] - 2026-11-11

### Security

- Fleet dependency sweep: joserfc 1.8.0 (GHSA joserfc alerts 51/52), fastmcp/fastmcp-slim 3.4.11 (floor
  raised to >=3.4.10), filelock 4.2.10, virtualenv 21.15.6, plus a full `uv lock --upgrade`.
- GitHub Actions: setup-python v7.1.0, setup-uv v10.3.3, codeql-action v4.39.1.

## [6.0.15] - 2026-10-28

### Fixed

- Re-release of 6.0.14: pin the router reusable workflows to genefoundry-router v0.10.10, whose
  refreshed control ledger lets the container release pass "Enforce fleet release controls" (6.0.14 was
  tagged but never published).

## [6.0.14] - 2026-10-28

### Security

- Authlib 1.9.1 (CVE-2026-96760 critical, CVE-2026-114615/114616 high) and dnspython 2.9.0
  (CVE-2026-114605 high); both transitive, lock-only bump.

## [6.0.13] - 2026-10-20

### Security

- certifi 2026.10.19: drops emSign root CAs whose intermediate CA keys were compromised (critical).

### Changed

- Unify on Python 3.14 (requires-python, tooling, CI single-version matrix, router reusable workflows v0.10.5); cancel superseded PR runs; Dependabot no longer proposes Python minor jumps.

## [6.0.12] - 2026-10-20

### Security

- Raise the `mcp` floor to `>=1.30.0` and lock `mcp` 1.30.0 to clear the open Dependabot alert (medium).

### Changed

- Dependency bumps: `mcp` 1.30.0, `fastapi`, `pydantic`, `pydantic-core`, `pydantic-settings`, `ruff`, `mypy`, `pre-commit`, `typer`, and other transitive packages.
- GitHub Actions bumps: `astral-sh/setup-uv` v10.3.0, `actions/upload-artifact` v7.0.2, `github/codeql-action` v4.38.3.
- Pin the genefoundry-router reusable workflows to v0.10.4.

## [6.0.11] - 2026-10-04

### Fixed

- Add HGVS normalization pass stripping transcript version decimals from RefSeq and Ensembl accession prefixes before querying NCBI LitVar2 (#134).

## [6.0.10] - 2026-10-04

- Cap the NPM deployment container at 256 processes in both Compose resource contracts.

## [6.0.9] - 2026-10-03

- Update PyJWT to 2.15.0, AnyIO to 4.14.2, and virtualenv to 21.7.13; preserve the open orjson and Ruff targets.
- Refresh the pinned Python 3.14 base image, GitHub Actions, and router v0.9.3 reusable container workflows.


## [6.0.8] - 2026-09-18

- Consolidated Dependabot dependency updates (pydantic, typer, gunicorn, ruff, mypy).
- Updated action pins and reusable workflows to genefoundry-router v0.9.1.
- Configured Dependabot grouping for python and github-actions ecosystems.

## [6.0.7] - 2026-09-02

- Deploy: declare `expose: ["8000"]` in `docker/docker-compose.npm.yml` (routing already
  publishes no host port) so the fleet controller's `validate-deployed-overlay` gate passes;
  bump both reusable container workflows to the reviewed router v0.8.5 revision and declare
  `deployed_compose_files` in `container-release.json`.

## [6.0.6] - 2026-09-02

- Deploy: drop the contradictory `deploy.restart_policy`; the container now restarts
  `unless-stopped` like every sibling service and survives host reboots.

## [6.0.5] - 2026-09-02

- Deploy: declare the image's numeric uid:gid in docker/docker-compose.npm.yml so the fleet
  controller can deploy the service; a guard test keeps `user` out of the release Compose files.

## [6.0.4] - 2026-08-31

- Consolidated current runtime, tooling, and workflow maintenance updates; both
  reusable container workflows now pin the reviewed router v0.8.3 revision.

## [6.0.3] - 2026-08-10

Consolidated Dependabot maintenance release. No REST or MCP surface change.
Research use only; not for clinical decision support.

### Security

- Updated locked `cryptography` to 50.0.0, closing CVE-2026-69247 while
  preserving the fail-closed HIGH/CRITICAL container scan.

### Changed

- Updated Uvicorn to 0.52.1, Typer to 0.27.1, FastMCP to 3.4.6 and Ruff to
  the current 0.16.x release.
- Re-pinned both reusable container workflows to reviewed router v0.7.4.

## [6.0.2] - 2026-07-30

CI now exercises the interpreter this project actually ships. No runtime, REST or
MCP surface changes. Research use only; not for clinical decision support.

### Changed

- **CI runs a Python matrix (`3.12`, `3.14`) instead of a single 3.12 job.** The
  container ships `python:3.14-slim` in both build stages, but the test suite only
  ever ran on 3.12 — the image was exercised on 3.14 by `container-ci`/`conformance`,
  yet a 3.14-only stdlib or typing regression inside `litvar_link/` would have
  reached production untested. This is a matrix, not a swap: 3.12 stays because it
  is the declared `requires-python` floor, and dropping it would make that floor a
  false claim. The coverage gate still runs once, on 3.14.
- **The CI job now exports `UV_PYTHON` from the matrix entry.** Without it the matrix
  would have been decorative: this repo pins `.python-version` to `3.12`, and uv
  honours that file over whatever `actions/setup-python` puts on `PATH`, so every
  `uv sync`/`uv run` rebuilt the environment on 3.12 and both legs would have tested
  the same interpreter while reporting two. `UV_PYTHON` outranks `.python-version`,
  so the file still gives local development a deterministic default while CI runs
  the interpreter each leg is named after.

### Notes

- `requires-python` deliberately stays `>=3.12`, ruff's `target-version` stays
  `py312` and mypy's `python_version` stays `3.12`. All three track the supported
  *floor*, not the shipped interpreter: `>=3.12` is satisfied by the 3.14 container,
  and a `py314` ruff target would let the `UP` rules rewrite code into syntax the
  declared floor cannot run. Raising the floor would also contradict the
  `Python 3.12+` badge that README Standard v1 pins by exact string in the vendored
  `scripts/check_readme.py`.
- `docker/Dockerfile` and `container-release.json` are unchanged; this release only
  closes the gap between what CI tests and what the image runs.

## [6.0.1] - 2026-07-30

Consolidated Dependabot sweep. No runtime, REST or MCP surface changes.
Research use only; not for clinical decision support.

### Changed

- Re-vendored the behaviour conformance gate from genefoundry-router `56db958`
  (`docs/conformance/behaviour.py` blob `c69801687`) and live-validated this
  backend against the current behaviour gate.
- **Lint policy is pinned to this repo instead of to Ruff's defaults.**
  `[tool.ruff.lint]` now uses `select` rather than `extend-select`. Ruff 0.16
  grew its implicit default rule set from 59 to 413 rules, so `extend-select`
  would have silently enrolled the repo in ~350 rules it never opted into (47
  findings, 22 of them false positives on the untrusted-content fixtures that
  deliberately embed control and bidi characters). The rule list is unchanged
  and already supersets Ruff's pre-0.16 default (`E4`/`E7`/`E9` + `F`), so the
  enforced policy is byte-identical to 0.15.

### Build

- `fastapi` 0.139.0 -> 0.141.1, `prometheus-client` 0.25.0 -> 0.26.0,
  `typer` 0.26.8 -> 0.27.0, `ruff` 0.15.21 -> 0.16.0,
  `pre-commit` 4.6.0 -> 4.6.1.
- Pinned GitHub Actions refreshed: `actions/checkout` v7.0.0 -> v7.0.1,
  `actions/setup-python` v6.3.0 -> v7.0.0, `astral-sh/setup-uv` v8.3.2 ->
  v9.0.0. Every SHA was verified against its upstream tag. The
  `genefoundry-router` reusable-workflow pins are unchanged.

## [6.0.0] - 2026-07-15

Closes the 2026-07-14 live MCP audit ([#66](https://github.com/berntpopp/litvar-link/issues/66)).
The behaviour gate now reports **CONFORMANT (42 pass, 0 fail, 0 UNGATED)**; it was
12 fail / 5 UNGATED.

### Fixed

- **The deployed container was not runtime-confined.** The hardening controls
  existed only in an unused production overlay while Strato renders the base +
  NPM Compose chain. Both actual deployment documents now enforce a read-only
  root filesystem, bounded non-executable `/tmp`, no-new-privileges, dropped
  capabilities, and an init process.
- **`get_variant_summary` was a dead tool.** It answered `error_code: internal`
  for its own canonical id (the one `search_genetic_variants` hands back) and
  `invalid_input` for a bare rsID — every input form it advertised. The response
  model declared `VariantDetailsItem` while the service built a `VariantDetails`
  and laundered it past mypy with `cast("Any", ...)`; pydantic rejected it at
  runtime on every call. It now works for canonical ids, rsIDs and HGVS/protein
  names, and echoes `resolved_variant_id` so the caller can see which record
  answered.
- **Fabricated `total`.** `total` was set to the page size, so `truncated` could
  never be true: `search_genetic_variants {"query":"BRCA1"}` reported
  `returned:25, total:25, truncated:false` — telling an agent it had seen every
  BRCA1 variant when it had seen 0.2% of them.
- **A confidently false clinical statement.** `search_gene_variants` reported
  `pathogenic_count: 0, uncertain_count: 13264` for BRCA1. LitVar2's gene endpoint
  carries no clinical significance at all, and the absent field was being recoded
  as "uncertain" and counted. Absent is now UNKNOWN, and the counts are not
  emitted when nothing is classified. (Second instance: the buckets matched
  `"likely pathogenic"` with a space while LitVar2 emits `"likely-pathogenic"`.)
- **`not_found` for every argument error, on all six tools.** A typo'd argument
  name returned "The requested tool is not available", which makes a model strike
  the tool from its list permanently. The fleet's not-found guard had lost its
  registry-proven-unresolved gate, so it masked every known tool's real error.
  Argument errors are now actionable `invalid_input` frames naming the offending
  and the valid parameters; a genuinely unknown tool still gets the fixed,
  name-free `not_found`.
- **A typo'd gene symbol reported a false outage.** LitVar2 answers an unknown
  gene with HTTP 200 and an empty body; that raised, was retried 3× (~8.7s) and
  reported as a retryable `upstream_unavailable`. It is now an empty result.
- `limit=0` / `limit=-5` silently returned one row; they are now rejected.

### Added

- `_meta.pagination.{total_count, has_more, next_cursor}` on every collection
  tool, with the REAL upstream total where LitVar2 supplies one (13,264 variants
  for BRCA1; 885 PMIDs for rs1061170) and `null` where it genuinely does not.
- A working opaque `cursor` on `search_gene_variants` and `get_variant_literature`.
  13,164 of BRCA1's variants and 785 of rs1061170's PMIDs were previously
  unreachable through the MCP surface. An invalid cursor is an `invalid_input`
  error, never a silent first page.
- `examples`, bounds (`ge`/`le`), `maxLength` and a `pattern` on the input
  schemas (Tool-Schema Documentation Standard v1). Without `examples` the
  behaviour gate could not construct a valid call and reported all five data
  tools as UNGATED.
- The vendored Behaviour Conformance v1 gate (`tests/conformance/behaviour.py`),
  run against the real container in CI.

### Changed

- **BREAKING:** the fabricated top-level `total` and `truncated` fields are gone.
  Pagination lives in `_meta.pagination` (Response-Envelope Standard v1 §5).
- **BREAKING:** `search_gene_variants` no longer emits `pathogenic_count` /
  `benign_count` / `uncertain_count` when LitVar2 classifies nothing (it never
  does on that endpoint). It emits `classifications_available: false`,
  `unclassified_count`, and a note that this is not evidence of absent
  pathogenicity.
- **BREAKING:** `error_code: response_limit_exceeded` is retired — it was outside
  the closed six-code enum, so a client branching on `error_code` could not handle
  it. It maps to `invalid_input`.
- **BREAKING:** `outputSchema` is no longer published (Tool-Surface Budget v1 B3).
  It was 52% of the advertised surface, is optional in the MCP spec, and no model
  reads it. `structuredContent` is unaffected. Surface: 2,170t → 1,631t.

## [5.0.5] - 2026-07-14

### Changed

- **The NPM deployment pulls the released image instead of building from source.**
  `docker/docker-compose.npm.yml` is a pure overlay on `docker-compose.yml`, which
  defines `build:` — so the deployed chain (`docker-compose.yml -f
  docker-compose.npm.yml`) inherited it and the server rebuilt the image on every
  deploy, even though CI had already published an attested, digest-addressable image
  to GHCR. The overlay now does `build: !reset null` and requires `LITVAR_LINK_IMAGE`
  pinned to a digest, failing closed when it is unset. Nothing else changed:
  `container_name` (`litvar_link_server`, which NPM forwards to), the Compose project
  name, the healthcheck, networks and `command` are all preserved.

## [5.0.4] - 2026-07-13

### Build

- Re-pin the central container CI and release callers to the fixed GeneFoundry
  release standard (`58d011d`), which corrects seven latent defects in the
  reusable workflows. No runtime or MCP surface changes. Research use only; not
  for clinical decision support.

## [5.0.3] - 2026-07-13

### Build

- Adopt the GeneFoundry container-release standard: add SHA-pinned central
  container CI/release callers, typed `container-release.json`, digest-only
  production Compose, complete OCI image labels, and normalized Docker context
  exclusions. Research use only; not for clinical decision support.

## [5.0.2] - 2026-07-12

### Fixed

- Release the HTTP policy v1 remediation, including bounded retries, redirect
  handling, and upstream request safety controls. Research use only; not for
  clinical decision support.

## [5.0.1] - 2026-07-11

Security patch (non-breaking). Closes the **FastMCP-core not-found reflection**
surface (Response-Envelope Standard v1.1 §Error-message sanitation fast-follow):
FastMCP core and the MCP SDK reflect the caller's OWN requested tool name /
resource URI / prompt name -- with any control/zero-width/bidi/NUL code points --
back to the caller and to logs BEFORE this repo's error boundary runs. A
caller self-reflection surface (Low-Medium): the bytes are supplied by, and
reflected to, the same caller, but they also land in shared operator logs and in
an agent's tool-result context. Research use only; not clinical decision support.

### Fixed

- **Unknown tool name is no longer echoed.** A new `NotFoundGuard` middleware
  preflights the tool registry (`get_tool` returns `None` for an unknown/disabled
  tool) and returns a fixed, name-free `not_found` envelope (`_meta.tool` is
  `null`) before core dispatch, instead of FastMCP's `Unknown tool: '<name>'`
  which echoed the caller-supplied name into the TextContent mirror and logs.
- **Unknown resource URI is no longer echoed.** `on_read_resource` re-raises a
  fixed, URI-free `ResourceError` for any read failure; a protocol-handler
  backstop covers the raw dispatch path.
- **Unknown prompt name is no longer echoed.** The protocol-handler backstop
  wraps the raw `prompts/get` handler so FastMCP core's `Unknown prompt: '<name>'`
  never reaches the JSON-RPC error frame (the only layer covering this surface).
- **Framework validation logs are scrubbed.** A logging filter neutralizes the
  FastMCP-core / MCP-SDK records that echo the caller name/URI at ANY level
  (`Tool cache miss for <name>`, `Handler called: ... <name/uri>`, `Failed to
  validate request: <uri>`, and the `AggregateProvider` provider-fault warning
  `Error during get_tool('<name>') from provider ...: <exc>` -- whose `operation`
  embeds the requested name/URI verbatim), attached to the source loggers (incl.
  root, `fastmcp.server.providers.aggregate`, and the non-propagating `fastmcp`
  Rich handlers). See `litvar_link/mcp/notfound_guard.py`.

All error messages are fixed server-authored constants -- no requested name/URI,
`str(exc)`, or upstream detail is ever interpolated (sanitation strips code points
but not injection prose). No success schema or error-envelope shape changed.

## [5.0.0] - 2026-07-11

Adopts **Response-Envelope Standard v1.1 untrusted-content fencing**
(`genefoundry-router` `docs/RESPONSE-ENVELOPE-STANDARD-v1.1.md`). Defense in
depth: upstream free text is now typed as data at the MCP boundary so hosts
never confuse retrieved content with instructions. Research use only; not
clinical decision support.

### BREAKING

- **`search_genetic_variants` full-mode `/results/*/match` is now a typed
  `untrusted_text` object**, not a bare string. LitVar2's autocomplete
  `match` field carries an HTML-highlighted search snippet built from
  upstream free text (`AutocompleteVariantItem.match`,
  `litvar_link/models/endpoint_specific.py:55`); it was previously passed
  through unfenced in `response_mode="full"` (`existing_sanitization:
  compact allowlist drops it; full-mode HTML snippet unstripped`). Every
  populated `match` is now normalized (NFC), stripped of control/zero-width/
  bidi-override code points, and wrapped as `{kind: "untrusted_text", text,
  provenance: {source, record_id, retrieved_at}, raw_sha256}` via the new
  `litvar_link/mcp/untrusted_content.py` (copied verbatim from the released
  PubTator reference fence). `provenance.source` is `"litvar"`;
  `provenance.record_id` is the LitVar variant id (`_id`/`id`, falling back
  to `rsid`). `raw_sha256` is the SHA-256 of the pre-normalization raw UTF-8
  bytes. The fence does **not** strip HTML markup -- that is a presentation
  concern, not a security boundary; only control/zero-width/bidi code
  points are removed. `response_mode="compact"` is unaffected -- it already
  dropped `match` and continues to.
- **`get_variant_summary` full-mode `/result/match` is now fenced the same
  way** (a missed-surface fix beyond the original inventory pointer):
  `VariantDetails` (the model this tool actually returns; `record.match`
  reaches it via inheritance from `Variant`,
  `litvar_link/models/variants.py:98`) permits the same upstream `match`
  field, even though the "variant details" endpoint does not normally
  populate it. Fenced defensively so an unexpected non-null value can never
  pass through unfenced.
- **`kind` is now declared in the array-ITEM output schema**, not only
  advertised structurally: `search_genetic_variants`'s `output_schema`
  documents `results[].match` as the `untrusted_text` object (`kind` const)
  via a new `SEARCH_GENETIC_VARIANTS_OUTPUT_SCHEMA`; `get_variant_summary`
  documents `result.match` likewise. `additionalProperties: true` is
  preserved throughout so `full` mode's raw-upstream-passthrough contract for
  every other field is unaffected.
- A response-level object-count ceiling is now enforced by aggregating
  **every** fenced object across the **whole** response (not per-record)
  into one `enforce_untrusted_text_limits` call:
  `search_genetic_variants` passes `max_objects=100` (its own `limit`
  maximum, not the generic 128 default); `get_variant_summary` uses the
  128 default (single-record tool). Exceeding either ceiling raises a typed
  `UntrustedTextLimitError`, per the standard's explicit-error requirement --
  expected to never fire in practice since `apply_limit` already truncates
  `search_genetic_variants` output to 100 rows before this check runs.
- **New closed `error_code` value `response_limit_exceeded`** (in addition to
  the existing `invalid_input` / `not_found` / `ambiguous_query` /
  `upstream_unavailable` / `rate_limited` / `internal` set): a
  `UntrustedTextLimitError` reaching the MCP boundary is now classified to
  this typed, non-masked code (verbatim diagnostic message, e.g. `untrusted
  object count N exceeds ceiling M`) instead of the generic, masked
  `internal` code.

### Security

- **Upstream error bodies are no longer echoed to the model.** A caller can
  influence the query LitVar2 reflects into a 4xx response body; that body
  (`raise_for_status_code` puts a preview of it into `LitVarAPIError`) was
  previously surfaced verbatim in the tool error-envelope `message` (both
  `structured_content` and the `TextContent` mirror), so injection prose and
  zero-width/BOM/bidi controls reached the model. The MCP boundary now returns
  a fixed, upstream-body-free message for these errors (the actionable guidance
  still travels in `recovery_action`); the raw body is deliberately not logged
  either, preserving the `4.0.0`/`3.0.2` no-PII-in-logs invariant. Our own
  developer-authored validation/rate-limit/timeout messages are still surfaced.
- **All caller-visible error messages are stripped of control/zero-width/bidi
  code points** (the same set the untrusted-text fence removes) as a defensive
  backstop.

### Fixed

- **Empty-string `match` is now the typed `untrusted_text` object, not a bare
  `""`.** Previously an empty `match` bypassed fencing and was emitted as a
  bare string by both full-mode tools, contradicting the declared
  `anyOf[null, UntrustedText]` schema and being skipped by the limit collector.
  Any present `str` value (including `""`) is now fenced; an absent or `null`
  `match` is left as `null` (the schema's null branch).

## [4.0.0] - 2026-07-10

### Security

- Enforce exact configurable Host and Origin allowlists across every HTTP
  route, with safe loopback defaults, wildcard rejection, explicit production
  proxy hosts and browser origins, and native FastMCP protection in depth.
  FastMCP is upgraded to 3.4.4.

### Changed (BREAKING)

- Host and Origin admission is now default-deny outside the configured
  loopback values. Non-loopback and reverse-proxy deployments must list their
  exact public names in `LITVAR_LINK_ALLOWED_HOSTS`; browser deployments must
  couple `LITVAR_LINK_ALLOWED_ORIGINS` with the matching CORS origins.

## [3.0.3] - 2026-07-07

Release-merge of the 3.0.2 security hardening (see below) with the consolidated
Dependabot dependency sweep. Supersedes the two colliding 3.0.2 tags.

### Changed

- **Dependency bumps (Dependabot #46).** `fastapi>=0.139.0`, `uvicorn[standard]>=0.50.0`,
  `fastmcp>=3.4.3`, `typer>=0.26.8`, and `ruff>=0.15.20` (dev). Lockfile regenerated.
- **Ignore local docker secrets.** `.env.docker` (production secrets) is now
  git-ignored; the tracked `.env.docker.example` is unaffected.

## [3.0.2] - 2026-07-07

Inbound-boundary security hardening. The backend is unauthenticated by design
and reachable only through the router / reverse proxy; these changes remove
identifier leakage into logs and close two default-open network/CORS footguns.

### Security

- **No PII in logs (M3).** Route handlers and the shared logging helpers no
  longer emit variant/rsid/gene/query identifiers. `log_api_request` logs the
  upstream host only (never the identifier-bearing URL path); `log_mcp_tool_call`
  logs sorted param *key names* only; `log_error_with_context` logs the
  exception *type* and context *key names* only.
- **Cache logs.** Cache-operation logs now record the cache *namespace* only
  (`search_variants`, `variant_details`, …) instead of a key built from the raw
  call arguments (which embedded rsIDs/HGVS/queries).
- **Traceback leak.** `log_error_with_context` no longer passes `exc_info=True`;
  the production JSON renderer expanded it into a traceback whose `exc_value`
  re-embedded the exception message (e.g. `No LitVar2 variant found for
  '<rsid>'`), defeating the field-level redaction.
- **CORS credentials off by default.** `cors_allow_credentials` now defaults to
  `False` (this backend has no cookies/session). Startup fails closed if an
  operator pairs `cors_allow_credentials=True` with a wildcard `*` origin.
- **Loopback-bound dev compose.** `docker/docker-compose.yml` binds the host
  port to `127.0.0.1` so copying the file to a server never publishes the
  unauthenticated backend on the public IP. Production overlays keep
  `ports: !reset []` (expose-only behind the proxy).

## [3.0.1] - 2026-07-03

### Fixed

- MCP `initialize` now advertises the package version in `serverInfo.version`
  instead of leaking the FastMCP framework version. `create_litvar_mcp` passes
  `version=__version__` to the `FastMCP(...)` constructor.
- `__version__` is now single-sourced from installed package metadata
  (`importlib.metadata.version("litvar-link")`) instead of being hardcoded in
  `litvar_link/__init__.py`, so `pyproject.toml [project].version` is the sole
  source of truth across `serverInfo.version` and `/health`. A guard test
  (`tests/unit/test_version_single_source.py`) locks the invariant.

## [3.0.0] - 2026-07-03

Adopts the ratified **GeneFoundry Response-Envelope Standard v1** (flat banner;
`docs/RESPONSE-ENVELOPE-STANDARD-v1.md` in `genefoundry-router`, OQ4 -> Option
A). Every MCP tool now routes through a rewritten `litvar_link/mcp/errors.py`
boundary (`run_tool`) plus a new `litvar_link/mcp/envelope.py` shaping module.

### BREAKING

- Success responses are now banner-wrapped: `{"success": true, results|result,
  "_meta": {tool, request_id, elapsed_ms, source, unsafe_for_clinical_use}}`.
  `resolve_rsid` and `get_variant_summary` now nest their single-record payload
  under `result`; `get_server_capabilities` nests the discovery document under
  `result`. `search_genetic_variants`, `get_variant_literature`, and
  `search_gene_variants` already used the fleet-canon `results` key and are
  unchanged in shape (only the banner/`_meta` wrapping is new).
- Execution errors are no longer raised as `fastmcp.exceptions.ToolError`
  subclasses. They are classified into a closed `error_code` enum
  (`invalid_input` · `not_found` · `upstream_unavailable` · `rate_limited` ·
  `internal`) and RETURNED as a flat in-band envelope (`error_code`, `message`,
  `retryable`, `recovery_action`, `_meta`), wrapped in a
  `fastmcp.tools.tool.ToolResult(is_error=True)` so the wire `isError` flag is
  still set (verified against the installed fastmcp 3.4.2 API).
- `litvar_link.mcp.errors.ToolInternalError` is removed; internal failures are
  now the `error_code: "internal"` envelope branch instead of a raised class.

## [2.0.1] - 2026-06-29

Adopt the **GeneFoundry Container & Deployment Hardening Standard v1** (closes #28):
pin the base image by digest (`python:3.14-slim@sha256:b877e50…`), harden the prod
compose overlay (read-only rootfs + tmpfs scratch, `cap_drop: ALL`,
`no-new-privileges`, `init`, pids limit, `ports: !reset []`), disable the unused
gunicorn control socket so the read-only rootfs boots cleanly, and never send CORS
credentials with a wildcard origin.

## [2.0.0] - 2026-06-15

Adopts the **GeneFoundry Tool-Naming Standard v1** so the server composes
cleanly behind the `genefoundry-router` gateway (mounted under the `litvar`
namespace → tools surface as `litvar_<tool>`).

### Added

- Domain `tags` on every data tool (`variant`, `gene`, `literature`) so the
  gateway can filter/curate the surfaced toolset.
- `tests/unit/test_tool_names.py`: CI guard asserting every registered tool
  name matches `^[a-z0-9_]{1,50}$` and starts with a canonical verb
  (`get|search|list|resolve|find|compare|compute`), and is not self-prefixed
  with the `litvar` namespace token.
- README note documenting `serverInfo.name` and the `litvar` gateway namespace
  token.

### Changed

- `__version__` reconciled with `pyproject.toml` (was desynced at `0.1.0`).

### BREAKING

- **Tool renamed:** `lookup_rsid_availability` → `resolve_rsid` (`lookup` is a
  banned verb synonym under the standard; `resolve` fits the rsID-resolution
  semantics). No deprecation alias — update callers immediately.
- **Argument renamed:** `search_gene_variants` arg `gene_name` → `gene_symbol`
  (fleet-canon argument name).
- **Argument renamed:** the rsID tool (`resolve_rsid`) arg `rsid` →
  `variant_id` (fleet-canon `variant_id` covers CHROM-POS-REF-ALT or rsID,
  aligning with `get_variant_summary` / `get_variant_literature`).

## [1.0.0] - 2026-06-01

The stack-modernization release: litvar-link adopts the sibling `*-link`
house style for tooling, packaging, governance docs, file/function size
discipline, and an explicit MCP facade.

### Added

- `AGENTS.md` as the agent source of truth, with a minimal `CLAUDE.md`
  pointer.
- `docs/architecture.md`, `docs/development.md`, and `docs/configuration.md`.
- `Makefile` house spine with a `make ci-local` gate; `scripts/check_file_size.py`
  plus `.loc-allowlist` for the 600-line file budget and the ~60-line
  per-function cap.
- PEP 735 `[dependency-groups] dev`; a committed `uv.lock`.
- `.pre-commit-config.yaml` and `.editorconfig`.
- GitHub Actions workflows (ci, docker, release, security, container-security)
  and Dependabot.
- Explicit `litvar_link/mcp/` facade with one module per tool, plus a
  `get_server_capabilities` discovery tool.
- MCP response affordances over the existing capabilities: `response_mode`
  (`compact`/`full`), result `limit`/truncation, and a `recommended_citation`
  contract on literature results.
- `.github/pull_request_template.md`.

### Changed

- Build backend migrated from setuptools to hatchling; project managed with
  `uv`.
- Linting consolidated to Ruff (the conflicting `.flake8` config is removed);
  ruff rule set widened (E, W, F, I, N, UP, B, C4, S, T20, SIM, RUF) plus the
  `C901`/`PLR0915` function-size guards.
- mypy strict mode retargeted to Python 3.12.
- CLI ported from argparse to typer.
- MCP wiring moved from `FastMCP.from_fastapi` (auto-generated, with a fragile
  `mcp_custom_names` map) to an explicit hand-authored facade; the five tool
  names and semantics are preserved.
- Config now uses `env_nested_delimiter="__"`, so nested settings are
  addressed as `LITVAR_LINK_API__BASE_URL`, `LITVAR_LINK_CACHE__TTL`, etc.;
  the `.env*.example` files are rewritten to match.

### Fixed

- MCP tool-name mapping: tool names are now declared explicitly, eliminating
  the auto-mapping mismatch where some `mcp_custom_names` keys resolved to
  nothing.
- Environment-to-config wiring: documented env vars now map to the nested
  `api.*` / `cache.*` settings fields via the `__` delimiter.

### Removed

- `.flake8` (Ruff is the single linter).
- Dead `mkdocs*` toolchain declarations (no `mkdocs.yml` exists).

### BREAKING

- **Python floor raised to `>=3.12`.** Support for Python 3.9, 3.10, and 3.11
  is dropped to match the sibling `*-link` servers and enable modern typing.
- **Nested env-var addressing changed** to the `__` delimiter
  (`LITVAR_LINK_API__BASE_URL`, `LITVAR_LINK_CACHE__TTL`). Update `.env`
  files and deployment configs accordingly; see `docs/configuration.md`.

[Unreleased]: https://github.com/litvar-link/litvar-link/compare/v2.0.0...HEAD
[2.0.0]: https://github.com/litvar-link/litvar-link/compare/v1.0.0...v2.0.0
[1.0.0]: https://github.com/litvar-link/litvar-link/releases/tag/v1.0.0
