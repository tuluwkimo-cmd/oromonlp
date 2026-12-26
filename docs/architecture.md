# Architecture

```mermaid
flowchart LR
  W[Wikipedia API] --> C[collect_wikipedia.py + dedupe.py] --> D[(JSONL corpus)]
  M[MasakhaNEWS] --> E[experiments/]
  D --> E --> R[(results JSON)]
  subgraph Library: src/oromonlp
    P[preprocessing] --> T[tokenization] --> A[analytics]
    T --> S[spelling]
    L[langid]
    V[evaluation + dataset]
  end
  D --> B[build_site.py]
  R --> B
  Library --> B --> U[Static web demo: Python runs in the browser with Pyodide]
```

The library has no third-party dependencies, so the same tested code runs on a computer and in the browser.
Experiments use NumPy only. The demo has no server: typed text never leaves the device.
