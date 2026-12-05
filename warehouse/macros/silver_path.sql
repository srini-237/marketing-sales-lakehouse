{% macro silver_path(entity, filename) -%}
  {%- if target.name == 'cloud_prod' -%}
    @silver_stage/{{ entity }}/dt={{ var("run_date") }}/{{ filename }} (FILE_FORMAT => 'parquet_format')
  {%- elif target.name == 'ci' -%}
    read_parquet('tests/fixtures/silver/{{ entity }}/dt={{ var("run_date") }}/{{ filename }}')
  {%- else -%}
    read_parquet('s3://marketing-lakehouse.srini/silver/{{ entity }}/dt={{ var("run_date") }}/{{ filename }}')
  {%- endif -%}
{%- endmacro %}
