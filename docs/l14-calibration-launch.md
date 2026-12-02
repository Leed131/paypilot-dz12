# One-shot six-build calibration launch

Local preparation only. This workflow has not been published or run and makes no model calls during local verification. It does not modify the existing `eval-gate.yml`.

## Reviewed source and sealed labels

Publish these reviewed files in a source commit before launching:

- `ci/l14_guard.py`, `ci/l14_compute.py`, `ci/l14_score.py` from `l14-work/integration/ci/`.
- Unmodified `evals/agent/triage.py` and `scripts/heal_report.py` from kit `3fb257426689730589e56e052a4c958f0aac5518`.

The agent and scorer hashes are enforced by the existing guards. No instructor labels, scores or proposals are needed.

Replace the two workflow placeholders with that source commit and the actual commit containing all six human labels and raw reports. The labels commit must contain no proposal files. Publish the workflow **before** creating the launch file. Neither ordinary commits nor edits to this workflow start calibration.

## Explicit launch

Once the complete labels, executable source and surface-audit rule have been reviewed and committed, create `evals/healer/run-calibration.json` as the **only file** in a new commit on `lab/healer-calibration`. Use this exact schema with the real pins and a unique intent ID:

```json
{
  "schema": "l14-six-build-calibration-intent-v1",
  "intent_id": "l14-six-YYYYMMDD-01",
  "source_commit": "<reviewed source commit, 40 lowercase hex characters>",
  "labels_commit": "<sealed six-label commit, 40 lowercase hex characters>",
  "cohort_size": 6,
  "logical_calls": 12,
  "provider_request_upper_bound": 48
}
```

Push that single launch commit once. The workflow refuses a mixed commit, a modified or deleted launch file, a multi-commit push, and GitHub run attempts after the first. It also checks both pinned commits are ancestors of the launch revision. To prevent an accidental second run, leave the launch file in place after collecting the artifact. Do not delete and recreate it or replay its commit. A genuinely new invocation after an error requires a fresh reviewed plan and a deliberately changed trigger; it is not an automatic retry.

The paid step calls `l14_compute.py calibrate` with `L14_ALLOW_CALIBRATION=explicit-once`. Twelve logical calls are planned: one triage and one heal per B1–B6. The unchanged kit may make four provider attempts per logical call, so the declared upper bound is 48 HTTP attempts. `provider-attempts.json` records actual attempts and available usage; do not report twelve successful calls if the job stops early. No forecast or human time is inferred.

The job allows 60 minutes to accommodate the starter's existing per-request timeout and retry budget. A caught compute/scoring error proceeds to artifact upload; a forcibly cancelled run or lost hosted runner cannot guarantee that upload, so inspect the first run before planning any replacement.

## Permission and data boundaries

The GitHub token has only `contents: read`; checkout does not persist credentials. The model step receives the existing repository's `OPENROUTER_API_KEY`, with other provider keys and GitHub token environment variables blank. It runs only code from the reviewed source pin. The event checkout is read as evidence, never executed.

`l14_guard.py` creates a physically separate bundle without the ground-truth JSONL and recursively strips human label/action/reason/date/source fields. The model has no file tools. Human labels are joined back only in the following trusted, non-model scoring step. An artifact contains the launch receipt, input manifest, raw or partial model outputs, HTTP attempt audit, proposals and provisional kit scores. Neither the repository nor any PR is written by this workflow; no diff is applied and there is no deploy.

The artifact is named `l14-calibration-<run_id>` and is uploaded even when the compute/scoring step fails. Download it once and preserve partial attempts instead of rerunning. The official raw scores remain evidence; every proposed target/diff still needs the predeclared manual surface audit before final FHR or matrix is published. This six-build calibration is separate from the two-call PR comment demonstration.

## Root activation sequence

1. Commit and freeze the complete participant label file.
2. Commit reviewed integration source and the manual surface rule.
3. Replace both workflow pins, review this file and publish it without a launch file.
4. Create only the launch JSON in a new commit and update the branch once.
5. Observe the one resulting Actions run, preserve its artifact and audit real outputs.

No live provider, GitHub-write or native-Docker operation is part of this local implementation task.

`python3 l14-work/calibration-ci/validate_local.py` uses locally installed PyYAML to parse the workflow and runs eight synthetic Git-history checks without network access. The live job needs only Git and the hosted runner's Python standard library.
