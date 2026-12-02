### CI Triage Review (read-only)

- **Hypothesis:** `real_defect` (action: `fix_system`, confidence: `high`)
- **Evidence:** DIS-006: "check_dispute_eligibility.eligible = True, expected False" with the answer stating TX-0402 is eligible under the duplicate charge reason code and dispute window of 90 days; the system result contradicts the expected tool boolean, and DIS-001/DIS-002 show the answer uses 90 days instead of the expected 60 days
- **Report metadata:** `prompt_version=base.v1`, `set_hash=bef6e937ed2d`, `profile=clean+D19`, `judge_model=not-used`, `rubric_version=rubric.v1`, `elapsed=157.2s`
- **Suggested target (not applied):** `DEFECTS config (clean+D19 profile) / dispute-window policy in agent prompt base.v1` (`needs_human=True`, `blocked_by_boundary=False`)
- **Proposed change:** Revert the DEFECTS value from "D19" to "" so the dispute-window rule returns to 60 days and the eligibility check stops approving out-of-window transactions, then re-run the daily gate.
- **Artifact:** https://github.com/Leed131/paypilot-dz12/actions/runs/46950665937

Integration facts: compute token has contents: read and no PR-write.
A separate fixed publisher uses a PR-write token to post only this comment.
Configured model tag: anthropic/claude-haiku-5.5.
Baseline review selected the first failed case: DIS-001.
This mixed-failure CI comment is separate from the six-build calibration.
No proposal was applied; no source file was pushed or merged.
