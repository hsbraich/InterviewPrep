# Resource index

One file per track: `resources/<track>.md`. Each holds verified sources in its front matter. Claude cites only
URLs listed here or fetched and confirmed in the current session, and adds new ones after verifying them.
Rules are in `protocols/sources.md`.

## Entry format

```yaml
entries:
  - title: "The Python Tutorial"
    url: https://docs.python.org/3/tutorial/
    type: official-docs      # official-docs | spec | paper | book | article | talk | course
    version: "3.12"          # optional; give it for version-sensitive sources
    verified: 2026-12-08     # YYYY-MM-DD, the day the URL was fetched and confirmed
    note: "Optional: which part is relevant"
```

Required: `title`, `url` (http or https), `type`, `verified`. `academy validate` rejects anything else.

## Tracks

python, algorithms, databases, backend, distributed-systems, system-design, practical-engineering, fintech,
infrastructure, leadership, pair-programming, ai-assisted-coding.
