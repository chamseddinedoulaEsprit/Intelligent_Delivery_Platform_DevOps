# Final implementation status

The validation interface contains exactly these selected IDs:

`1.01 1.02 1.04 1.07 2.01 2.02 2.03 2.08 3.03 3.04 3.05 3.06 4.02 4.03 4.04 4.09`.

The replaced identifiers (`1.03`, `3.01`, `3.02`, `4.01`) remain readable only
for preserved historical traces. They cannot be submitted as current laboratory
ideas. The compatibility mapping is recorded in
`demo/devops_portal/prototype_lab/catalog.py`.

Every detail page exposes the six requested university fields, a fixed fixture
action, owner-scoped memory links, evidence/limitations and an execution trace.
The trace records `COMPLETED`, `PARTIAL`, `WAITING_DATA`, `FAILED` and
`TIMED_OUT`; an unavailable external backend remains visible as a blocker.
