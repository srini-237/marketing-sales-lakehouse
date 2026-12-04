# ADR-001: Backblaze B2 + DuckDB httpfs Direct Scan & FinOps Caps
- **Context:** Cloud data warehouses incur idle compute costs, while downloading full Parquet partitions locally wastes disk and egress bandwidth.
- **Decision:** Store Bronze/Silver data on Backblaze B2 (S3-compatible) and query in-place using DuckDB `httpfs` HTTP Range Requests with 75% alert / 100% hard daily caps.
- **Consequences:** Zero permanent infrastructure cost ($0/month) with projection/filter pushdown.
