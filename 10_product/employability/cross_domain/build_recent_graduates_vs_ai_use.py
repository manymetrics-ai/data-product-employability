"""Integration with the AI Market data product (approved by the owner on 01/01/2027).

Reads the Gold output of `data_product_ai_market` through its data contract (`ai_market_output_gold` 1.0.0): read-only,
no shared schema, no shared job. Builds `fct_recent_graduates_vs_ai_use_annual`: the employment rate of recent graduates
(Eurostat edat_lfse_24, tertiary education ED5-8, 20 to 34 years, 1 to 3 years since graduation, both sexes) next to the
share of enterprises with 10 or more employees that use AI (Eurostat, AI Market C9), for Spain and the EU-27, by year.
Both halves are Eurostat, so no INE figure is mixed in. Year and territory are the join keys. Shown side by side, never
as cause and effect. Eurostat did not publish the AI indicator in 2022: that year keeps the graduates figure and no AI value.
"""
import argparse

from pyspark.sql import SparkSession

NEEDED = {"breakdown_type_code", "breakdown_code", "year_code", "es_ai_use_pct", "eu27_ai_use_pct", "low_reliability_flag"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--catalog", required=True)
    ap.add_argument("--schema", required=True)            # data_product_employability
    ap.add_argument("--ai-market-schema", required=True)  # data_product_ai_market
    a = ap.parse_args()
    spark = SparkSession.builder.getOrCreate()
    c, s, m = a.catalog, a.schema, a.ai_market_schema

    # Contract check: the fields this product consumes must exist in the producer's Gold table.
    cols = set(spark.table(f"{c}.{m}.fct_ai_use_spain_vs_eu27").columns)
    missing = NEEDED - cols
    if missing:
        raise RuntimeError(f"AI Market contract broken, missing fields: {sorted(missing)}")

    spark.sql(f"""
    CREATE OR REPLACE TABLE {c}.{s}.fct_recent_graduates_vs_ai_use_annual
    COMMENT 'Recent graduates employment (Eurostat edat_lfse_24) next to enterprises using AI (Eurostat, AI Market C9), Spain and EU-27. Side by side, never cause and effect.'
    AS
    WITH ai AS (
      SELECT year_code, 'ES' AS territory_code, es_ai_use_pct AS ai_pct, low_reliability_flag
      FROM {c}.{m}.fct_ai_use_spain_vs_eu27 WHERE breakdown_type_code = 'size' AND breakdown_code = 'GE10'
      UNION ALL
      SELECT year_code, 'EU27_2020', eu27_ai_use_pct, FALSE
      FROM {c}.{m}.fct_ai_use_spain_vs_eu27 WHERE breakdown_type_code = 'size' AND breakdown_code = 'GE10'
    ),
    first_ai AS (SELECT MIN(year_code) AS y FROM ai),
    grads AS (
      SELECT year_code, territory_code, employment_rate_pct, cell_status_code, source_flag_code
      FROM {c}.{s}.fct_recent_graduates_employment_annual
      WHERE education_level_code = 'ED5-8' AND age_group_code = 'Y20-34' AND years_since_graduation_code = 'Y1-3'
        AND sex_code = 'T' AND territory_code IN ('ES', 'EU27_2020')
    )
    SELECT g.year_code,
           g.territory_code,
           g.employment_rate_pct AS recent_graduates_employment_pct,
           g.cell_status_code AS graduates_cell_status_code,
           g.source_flag_code AS graduates_source_flag_code,
           ai.ai_pct AS enterprises_ai_use_pct,
           ai.ai_pct IS NOT NULL AS ai_published_flag,
           COALESCE(ai.low_reliability_flag, FALSE) AS ai_low_reliability_flag,
           'Source: Eurostat (edat_lfse_24; isoc_eb_ai, isoc_eb_ain2)' AS citation_name,
           'Eurostat reuse policy, acknowledgement required' AS licence_name,
           'graduates: Gold fct_recent_graduates_employment_annual (ED5-8, Y20-34, Y1-3, T); AI: Gold fct_ai_use_spain_vs_eu27 (size GE10), contract ai_market_output_gold 1.0.0' AS derivation_formula_name
    FROM grads g
    CROSS JOIN first_ai
    LEFT JOIN ai ON ai.year_code = g.year_code AND ai.territory_code = g.territory_code
    WHERE g.year_code >= first_ai.y
    """)
    spark.table(f"{c}.{s}.fct_recent_graduates_vs_ai_use_annual").orderBy("territory_code", "year_code").show(20, False)


if __name__ == "__main__":
    main()
