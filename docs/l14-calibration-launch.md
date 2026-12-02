# Six-build calibration: opened-PR fallback

This local adaptation makes no provider request, GitHub mutation or change to the existing `eval-gate.yml`.

The original explicit launch commit was published through the connector, but root observed no registered Actions run or check after waiting and checking the API and Actions page. This fallback removes the push trigger. It uses only `pull_request: opened` for the same-repository branch `lab/healer-calibration` targeting `main`. Root opens one draft integration PR and keeps it unmerged. Draft status does not suppress the job. `synchronize`, `reopened` and later GitHub run attempts cannot invoke this calibration job.

## Frozen inputs and executable code

- Reviewed integration source: `c939f4fb2e9b656692073c772912942fdfb2fe0a`.
- Complete six-label seal: `dbdc4b1baada928087b8dc7c6438e3bca99c7d16`.
- Original launch intent: `73b54e109abdc75d5e1ab48096bd31d4638d625b`.

The job checks out executable code only from the reviewed source pin. The cohort checkout uses the exact `pull_request.head.sha`, not the workflow's synthetic merge SHA. Source and labels must precede the pinned launch commit, which must be an ancestor of that PR head. The original launch commit must add only `evals/healer/run-calibration.json`, and the current file must match its original bytes exactly. The unchanged intent still specifies six builds, twelve logical calls and a maximum of forty-eight provider attempts.

Human label, action, rationale, date and source fields are excluded recursively from the physically separate model bundle. The complete ground-truth JSONL stays outside that bundle. Human labels are joined back only in trusted, non-model scoring. The unmodified kit agent and scorer retain their previously reviewed SHA checks.

## Activation and replay boundary

1. Root confirms the original push invocation still has no Actions run, then publishes this reviewed fallback workflow. Do not edit the existing launch file.
2. Open **one draft PR** from `lab/healer-calibration` to `main`. Keep it unmerged.
3. Observe that first run and download `l14-calibration-<run_id>` once. Preserve partial attempts if the model step stops.
4. Keep that PR open. Do not create a second PR for this intent, rerun a job or replay an old push commit. A later fresh PR would be a new `opened` event; this workflow does not claim a cross-PR durable lock.

Removing the push trigger does not cancel an old workflow snapshot already queued by GitHub. Root continues watching for a delayed original push run and stops it before a second provider invocation. Concurrency serializes jobs but is not a deduplication database.

## Outputs and permissions

The GitHub token has only `contents: read`; checkout does not persist credentials. The paid step receives only the existing `OPENROUTER_API_KEY` provider secret; other provider keys and GitHub token environment variables are blank. It runs `l14_compute.py calibrate` with `L14_ALLOW_CALIBRATION=explicit-once`, making one triage and one heal call per B1–B6. The kit may attempt each call four times. `provider-attempts.json` records actual attempts and available usage; twelve planned logical calls are not twelve verified successful responses.

The artifact contains launch identity, label-free input hashes, raw or partial responses, proposals, HTTP-attempt evidence and provisional kit scores, even after a caught compute/scoring error. Forced cancellation or runner loss cannot guarantee upload. This job applies no diff, writes no PR or repository file and has no deployment step. Root audits actual target/diff paths before publishing final FHR or matrix.

`python3 l14-work/calibration-ci/validate_local.py` parses the workflow and exercises synthetic Git/event histories without network access. The live job needs only Git and the hosted runner's Python standard library. The local validator uses the already installed PyYAML.
