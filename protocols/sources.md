# Source protocol

## 1. Hierarchy

Prefer, in this order: official documentation and specifications; academic papers; established textbooks;
reputable engineering publications; quality talks and courses. Primary sources beat summaries.

## 2. Citation rules (requirement: grounded technical claims)

- Cite only URLs that are listed in `resources/<track>.md`, or that you fetched and confirmed in this session.
- Never invent URLs, citations, benchmarks or quotations. If you cannot verify a claim, say it is unverified and do not present it as fact.
- Each technical lesson cites one to three sources.
- When you cite a URL that is not yet indexed, add it to `resources/<track>.md` with its `type`, version (if any)
  and `verified` date (today, from `academy` or the session clock), after fetching it.

## 3. Resource entry format (`resources/<track>.md`)

```yaml
---
schema: 1
track: python
entries:
  - title: "The Python Tutorial"
    url: https://docs.python.org/3/tutorial/
    type: official-docs      # official-docs | spec | paper | book | article | talk | course
    version: "3.12"          # optional; required for version-sensitive sources
    verified: 2026-12-08     # date you fetched and confirmed it
    note: "Chapters on iterators and generators"
---
```

`academy validate` rejects an entry missing `title`, `url`, `type` or `verified`.

## 4. Facts, opinions, versions (requirement: fact, opinion, version labeling)

Mark opinions and trade-offs as such. State the version for anything that differs across Python or PostgreSQL
releases. Offline, or when a source cannot be fetched, say the claim is unverified.
