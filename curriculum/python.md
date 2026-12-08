---
schema: 1
track: python
tier: A
competencies:
  - {id: py.core-types-collections, title: "Types, collections and comprehensions", core: true, phase: 1, prereqs: []}
  - {id: py.functions-closures, title: "Functions, closures and scope", core: false, phase: 1, prereqs: [py.core-types-collections]}
  - {id: py.oop-dataclasses, title: "Classes, dataclasses and protocols", core: false, phase: 1, prereqs: [py.functions-closures]}
  - {id: py.iterators-generators, title: "Iterators and generators", core: true, phase: 1, prereqs: [py.core-types-collections]}
  - {id: py.decorators-context-managers, title: "Decorators and context managers", core: false, phase: 1, prereqs: [py.functions-closures]}
  - {id: py.exceptions-typing, title: "Exceptions and type hints", core: false, phase: 1, prereqs: [py.functions-closures]}
  - {id: py.testing-pytest, title: "Testing with pytest", core: true, phase: 1, prereqs: [py.functions-closures]}
  - {id: py.stdlib-packaging, title: "Standard library and packaging", core: false, phase: 2, prereqs: [py.core-types-collections]}
  - {id: py.memory-performance, title: "Memory model and performance", core: false, phase: 2, prereqs: [py.iterators-generators]}
  - {id: py.asyncio, title: "asyncio and cooperative concurrency", core: true, phase: 2, prereqs: [py.iterators-generators]}
  - {id: py.concurrency-multiprocessing, title: "Threads, processes and the GIL", core: true, phase: 2, prereqs: [py.asyncio]}
---

# Python

Catalog only. The outline, common pitfalls, interview angles and verified resources are added
just before the roadmap reaches this track (design D20). Until then this track is assessed from the
catalog above and taught only from verified sources.
