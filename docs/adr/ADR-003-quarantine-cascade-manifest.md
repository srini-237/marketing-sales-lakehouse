# ADR-003: Order-Level FK Quarantine & Standalone JSON Manifest
- **Context:** Dropping single bad line items corrupts order totals, and tight coupling between Python and dbt complicates orchestration.
- **Decision:** Quarantine entire `order_id`s on validation/FK failure and emit a standalone `run_metadata.json` manifest in Silver for dbt reconciliation tests.
- **Consequences:** Strict batch boundary isolation and automated row/order count verification.
