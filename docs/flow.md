# Flow diagrams

## LangGraph (generated from the code, one run per customer)
```mermaid
---
config:
  flowchart:
    curve: linear
---
graph TD;
	__start__([<p>__start__</p>]):::first
	calling(calling)
	detail(detail)
	decision(decision)
	human(human)
	__end__([<p>__end__</p>]):::last
	__start__ --> calling;
	calling -.-> decision;
	calling -.-> detail;
	decision -.-> __end__;
	decision -.-> human;
	detail --> decision;
	human --> __end__;
	classDef default fill:#f2f0ff,line-height:1.2
	classDef first fill-opacity:0
	classDef last fill:#bfb6fc
```

## The whole day
```mermaid
flowchart TD
  A[10 booked visits] --> C{Calling agent}
  C -- "1 confirm / 3 reschedule" --> D[Detail agent<br/>problem, landmark, slot]
  C -- "2 cancel" --> E[Decision agent]
  C -- "no answer x2, wrong key x3,<br/>urgent, do not call" --> E
  D <-- customer question --> R[(RAG: FAQ + prices)]
  D --> E
  E -- clear --> S[Book or release slot<br/>PostgreSQL]
  E -- unclear, urgent, unknown --> H[[Human queue<br/>graph paused by interrupt]]
  S --> W[Call waiting list in priority order<br/>for free slots]
  W --> C
```
