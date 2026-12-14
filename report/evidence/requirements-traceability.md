# Requirement coverage

Verified means the local slice defined in Chapter 4. Use implementation-status.md for source paths and test-results.md for B cases. P references identify associated phases, not completion of every phase task.

| ID | Requirement | Source evidence | Validation | Scope | Phases |
|---|---|---|---|---|---|
|FR-01|Seller scope|Principal and repository predicates|B02 and B03|Verified|P04, P20|
|FR-02|Connection|State, vault and read adapters|Linked fixture only|Partial|P07, P08|
|FR-03|Selection|Context loader and wizard|Scenario 3 and contract cases|Verified|P06|
|FR-04|Drafting|Creation graph and record|Scenario 4 and bounded evaluations|Verified|P09, P10|
|FR-05|Policy|Advertising predicates|B04 and B05|Verified|P05, P11|
|FR-06|Review|Hash and SQL decision|B06 and B07. Independent view missing.|Partial|P11|
|FR-07|Publication|Claim and recovery services|B08 to B11. Live recovery pending.|Partial|P12, P13|
|FR-08|Operations|List, detail and action routes|Scenario 7. Action safety incomplete.|Partial|P14|
|FR-09|Reporting|Cohort calculation|Scenario 8 and domain tests|Verified|P15, P16|
|FR-10|Diagnosis|Analysis graph and validator|Scenario 9 and evidence cases|Verified|P17|
|FR-11|Assistant|Persisted operation and SSE|Scenario 10 and replay cases|Verified|P18|
|FR-12|Control|Versioned administration and audit|Isolated API tests and scenario 11|Verified|P19|
