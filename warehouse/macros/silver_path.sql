{% macro silver_path(entity, filename) -%}
  {%- if target.name == 'ci' -%}
    'tests/fixtures/silver/{{ entity }}/dt={{ var("run_date") }}/{{ filename }}'
  {%- else -%}
    's3://marketing-lakehouse.srini/silver/{{ entity }}/dt={{ var("run_date") }}/{{ filename }}'
  {%- endif -%}
{%- endmacro %}
