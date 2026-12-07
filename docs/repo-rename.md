# Renaming the repository to `shreddeals` (owner, 2026-12-07)

GitHub keeps the repository's ID, history, issues, PRs, Actions secrets and variables, Pages settings and app installations through a rename. It redirects the old URLs and git remotes.

## Never renamed
The `salesscraper2.*` keys in visitors' browsers (`stars`, `views`, `layout`, `filterSections`, `recentSearches`). Renaming them would wipe everyone's saved views and stars (`CLAUDE.md`, "Links").

## Before
- Merge open PRs, or expect to update their branches afterwards.
- This PR: the stores' user agents point at shreddeals.com, and the README's workflow link is relative. Nothing else in the code names the repository.

## Rename (owner)
1. GitHub → the repository → **Settings → General → Repository name**: `shreddeals` → **Rename**.
2. Check that **Settings → Pages** still says Source: GitHub Actions with the custom domain `shreddeals.com`, and that shreddeals.com loads.

## After
| Who | Step |
|---|---|
| Owner | **Claude Code:** start new sessions on `pchoward/shreddeals`. The cloud environment and the nightly store-monitor routine list the repository by name, so update them, or ask Claude to re-attach the repository. |
| Owner | **Codex, Antigravity, Grok, opencode:** their GitHub app installations follow the repository. Re-select the repository wherever a tool stored its name. |
| Owner | Local clones work through the redirect; optionally `git remote set-url origin https://github.com/pchoward/shreddeals.git`. |
| Claude | Search for any remaining `pchoward/salesscraper2` links and update them. Old links in docs keep working through the redirect. |

Don't create a new repository named `salesscraper2` afterwards: that would break the redirect.
