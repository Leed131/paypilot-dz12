# L14 guarded integration

This source commit prepares the integration; it is not a performed healer measurement. The participant cohort is frozen separately before any model output. Instructor reference proposals and scores are not imported.

## Activation prerequisites

1. Root records all six actual participant labels and immutable report bytes in a Git commit. Label rows contain B1–B6, evidence, dates and the selected action.
2. Commit the reviewed integration scripts and unmodified baseline evals/agent/triage.py from kit 3fb257426689730589e56e052a4c958f0aac5518. The guard verifies its SHA-256 88bebf0c92389d42dd564a9285964daf367895d8c2f94460375afbc1ad5c8fa3.
3. Replace the two workflow placeholders with the actual integration-source commit and the commit containing all six human labels. The latter must be an ancestor of the PR revision and contain no proposal files.
4. Remove the deliberate "&& false" from the triage job only after those checks. The draft currently cannot make a model call.
5. The existing required daily remains the gate. Its job, release and deploy were preserved without changes.

## Permission boundary

The triage compute job has contents: read, no PR-write and no persisted checkout credentials. It runs only reviewed pinned code. Candidate PR files are data; the model sees a copied bundle containing only allowed factual fields, six reports and the frozen agent source. The keys label, correct_action, human_reason, labeled_on and label_source are removed recursively. The original ground-truth JSONL is not copied into that bundle.

A read-only GitHub token does not make the entire local filesystem read-only. The program writes output artifacts; it never applies a diff, pushes, merges or calls a GitHub write API.

The separate triage-comment job has a broader pull-requests: write token. Its fixed inline script, not the token itself, limits behavior to creating/updating one marked PR comment. It has no checkout and executes no PR or model-generated script. It accepts a SHA-bound bounded comment file from the same workflow run, obtains repo/PR identity from the event, and uses only three fixed GitHub comment API shapes. Model Markdown is fenced as inert text; the current-run artifact link is rendered separately.

Both jobs require a failed daily on a same-repository PR. There is no pull_request_target, privileged workflow_run, fork-secret workaround or self-hosted runner. An external fork does not receive the provider key.

## Baseline behavior is preserved

The starter agent is copied unchanged. Its review mode selects the first failed case and makes two logical model calls (triage then heal). The own D19 report has FX-003-S before DIS-006; the published rendering explicitly discloses that first-case selection and does not pretend this mixed-failure CI comment is the focused B1 calibration. Raw starter Markdown is preserved; only the inaccurate generic permission sentence is replaced in the publication rendering.

Calibration is a separate explicit invocation of l14_compute.py calibrate, requiring L14_ALLOW_CALIBRATION=explicit-once. It is not run automatically for every red PR. The loop calls the unmodified triage_one and heal_one once each for six sanitized input rows: 12 logical calls planned. A separate CI review adds 2 logical calls. The kit may attempt each network request up to four times; provider-attempts.json records actual HTTP attempts and available usage. Do not equate logical calls with provider requests.

A pre-existing output directory is export-only; the code refuses to overwrite it or silently repeat paid calls. The CI review is limited to the first GitHub run attempt. New attempts after an error require explicit inspection and a fresh approved invocation.

No API key, request header or complete payload is logged. A credential in a request body or response is rejected. On errors, preserve the attempt artifacts; do not infer missing proposals or successful calls.

## Post-generation scoring

The model-facing phase emits label-free raw triage/proposal files. Afterwards, l14_score.py verifies the same committed labels again, joins them to outputs, and runs the unchanged official scorer. That is a trusted non-model phase.

The official raw score is preserved as score.kit-raw.json. If there are no autonomous proposals, its fabricated zero-denominator percentage/interval is replaced with null and available=false in score.json.

Every score is marked requires_manual_diff_surface_review=true. The kit's substring classifier omits some workflow, gate, runs and tolerance changes; parent must inspect actual target/diff paths before presenting audited FHR and matrix. This wrapper does not silently fix baseline classification or apply proposals.

## Offline verification performed

Fifteen focused offline tests (portable repository paths and an explicitly created temporary fixture directory) cover incomplete/uncommitted/mutated labels and reports, report duplication/path traversal, recursive label stripping, missing key and replay refusal, retry observation using a fake opener, endpoint/credential leakage guards, zero-denominator handling, inert/bounded comment rendering, fixed comment endpoints and external-fork rejection.

All model/provider/GitHub-write/native-Docker calls during verification were zero. Synthetic fixtures existed only in temporary test directories and are not the participant's benchmark.

The download action is pinned to official actions/download-artifact v6 commit 018cc2cf5baa6db3ef3c5f8a56943fffe632ef53, verified by the GitHub API tag ref. Existing checkout/upload pins come from the already-tested own L13 workflow.
