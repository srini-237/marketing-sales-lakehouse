-- Phase 7: Snowflake FinOps & External Stage Provisioning
USE ROLE SYSADMIN;

CREATE DATABASE IF NOT EXISTS LAKEHOUSE_PROD;
CREATE SCHEMA IF NOT EXISTS LAKEHOUSE_PROD.GOLD;

-- FinOps Guardrail: Auto-suspend after 60s of inactivity to prevent idle credit burn
CREATE WAREHOUSE IF NOT EXISTS COMPUTE_WH_XS
  WITH WAREHOUSE_SIZE = 'XSMALL'
  AUTO_SUSPEND = 60
  AUTO_RESUME = TRUE
  INITIALLY_SUSPENDED = TRUE;

USE DATABASE LAKEHOUSE_PROD;
USE SCHEMA GOLD;

CREATE FILE FORMAT IF NOT EXISTS parquet_format
  TYPE = PARQUET
  COMPRESSION = SNAPPY;

-- External Stage pointing to Silver Parquet layer (requires Storage Integration / Credentials)
CREATE STAGE IF NOT EXISTS silver_stage
  URL = 's3://marketing-lakehouse.srini/silver/'
  FILE_FORMAT = parquet_format;
