# ADR-002: Deterministic Cohort Expansion & Day-7 Price Drift
- **Context:** DummyJSON provides only 208 users and static prices, preventing realistic SCD Type 2 and inactive-user `LEFT JOIN` testing.
- **Decision:** Deterministically expand to 2,500 users (reserving 10% as a zero-order cohort), generate 5,000 daily orders, and inject predictable price drift on Day 7.
- **Consequences:** Repeatable backfills that verify `COALESCE` handling for inactive users and historical surrogate key joins.
