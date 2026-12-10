# ADLC Scorecard Agent

A GitHub Actions agent that measures how well your team runs an **Agentic SDLC**. Every Monday it reads your pull requests, reviews and deployments, scores 11 of the 21 scorecard measures against ADLC maturity levels (1 Ad hoc → 5 Steered), runs the steering checks, and posts the result as an issue. If you add an Anthropic API key, it also writes a short steering note.

It measures value and judgment, not adoption: speed is always read next to stability, and "nobody ever says no to the agent" counts as a warning, not a win.

## What it measures from GitHub

| Measure | How it's computed |
|---|---|
| Lead time for changes | Median hours from first commit to merge (proxy for commit-to-production) |
| Deployment frequency | Successful runs of your deploy workflow (or releases) per week |
| Change failure rate | (Revert PRs + hotfix PRs) ÷ deploys (proxy) |
| Rework rate | Hotfix PRs ÷ merged PRs (proxy) |
| Agent PR first-pass acceptance | Agent PRs merged with no "changes requested" and no human commits |
| Human edits to agent code | Share of commits on agent PRs written by humans (proxy) |
| Agent change revert rate | Merged agent PRs later reverted |
| High-risk changes with a human approver | PRs touching high-risk paths with at least one human approval |
| Human override / rejection rate | Agent PRs closed unmerged or sent back with "changes requested" |
| Rubber-stamp rate | Agent PRs over 400 lines approved within 10 minutes of opening |
| Early-career pairing | Agent PRs reviewed by someone on your early-career list |

The other 10 measures (recovery time, escaped defects, security findings, pulse surveys, cost and so on) come from other systems. The report lists them as "Enter in sheet".

**Checks it runs:** speed outpacing stability · near-zero overrides (possible rubber-stamping) · high overrides (agent quality problem) · 25%+ rubber-stamp rate.

## Install (about 10 minutes)

1. **Copy the files** into your team repo, keeping the paths:
   ```
   .github/workflows/adlc-scorecard.yml
   .github/adlc-scorecard.yml
   tools/adlc_agent/collect.py
   tools/adlc_agent/requirements.txt
   tools/adlc_agent/test_collect.py   (optional)
   ```
2. **Tell it how to recognize agent work** in `.github/adlc-scorecard.yml` → `agents`. It matches on bot logins, PR labels (for example `agent-authored`) and commit trailers (for example `Co-Authored-By: Claude`). The most reliable option is asking the team to label agent PRs.
3. **Mark your high-risk paths** (`high_risk_paths`): auth, data, migrations, infrastructure, production config.
4. **Point it at your deployments** (`deployments`): the file name of your deploy workflow, or `source: releases`.
5. **Optional:** list early-career engineers in `early_career_logins`.
6. **Optional secrets** (Settings → Secrets and variables → Actions):
   - `ADLC_GITHUB_TOKEN`: a fine-grained token with read access to pull requests, contents and actions. You need it only to score several repos (list them under `repositories`).
   - `ANTHROPIC_API_KEY`: enables the AI-written steering note. If you leave it out, everything else still runs.
7. **Run it once:** Actions → *ADLC Scorecard Agent* → *Run workflow*. After that it runs every Monday.

## Where the results go

- **An issue** titled "ADLC Scorecard — <date>", labeled `adlc-scorecard`
- **The run summary** in the Actions tab
- **An artifact** with `scorecard.md`, `scorecard.csv` and `scorecard.json`
- **A paste-ready column** in the issue: the 21 values in sheet order, ready for `Measures!C2:C22` in the scorecard sheet

## Good to know

- **The thresholds are starting points.** They match the scorecard sheet; calibrate both together to your baseline before sharing scores.
- **The proxies are deliberately simple and labeled in the report.** If you have an incident tool, replace the change failure rate and rework proxies with real incident data.
- **Permissions are read-only** except `issues: write`, which it uses to post the report. To keep results off issues, set `report.post_issue: false` and rely on the run summary.
- **API use** is about four GitHub calls per closed PR. A 28-day window for a busy repo stays well within the Actions rate limit.
- **Tests:** `pip install pytest pyyaml requests && python -m pytest tools/adlc_agent`

Built on the Agentic Development Lifecycle (ADLC): humans steer, agents accelerate.
