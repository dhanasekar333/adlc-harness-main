# Modes and execution shapes

| User says | mode | execution | Notes |
| --- | --- | --- | --- |
| `8` / `ICSCP-8` | jira | single | |
| `ICSCP-11 ICSCP-12` | jira | sequential | in order given |
| `--all` | jira | sequential | all To-Do tickets, ordered by dependency |
| `--all --parallel` | jira | parallel | phases A/B/C, see parallel-waves.md |
| (empty) | jira | next | highest-priority To-Do ticket |
| free text | chat | chat | description becomes context; no Jira calls |
| key + extra text | needs_confirmation | | ask: ticket or description? |

Chat mode is lenient: no Jira comments, no Confluence docs, `skipped` gates allowed, branch `feature/<slug>`.
Jira mode is strict: all `pr_required_flags` must pass or be waived.
