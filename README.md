# data-product-employability

[Versión en español](README_ES.md)

Open data products built on Databricks Free Edition, with data contracts, quality gates before Bronze, governance as code and metric views.

> **Prototype.** This repository is a public prototype by manymetrics.ai. It uses only public, aggregated statistics. It is not an official statistic and it is not affiliated with any of the data publishers listed below.

## Products

| Folder | Product | Question it answers | Status |
|---|---|---|---|
| `10_product/employability` | Graduate employability | How do people with higher education fare in the labour market in Spain, by education level and field, and how does Spain compare with the EU? | Built (first release, January 2027) |

## Data sources

Every figure is shown next to its reference period.

| Source | Role | Access | Licence and citation |
|---|---|---|---|
| INE, Labour Force Survey (EPA), quarterly tables 67562 and 67576 | Current data | INE API | CC BY 4.0. "Source: INE" |
| INE, EPA sub-sample variables, tables 65607 and 65618 | Detail by field of education | INE API | CC BY 4.0. "Source: INE" |
| Eurostat, `edat_lfse_24` | EU comparison | Eurostat API | Reuse allowed with acknowledgement. "Source: Eurostat" |
| Eurostat, `isoc_eb_ai` and `isoc_eb_ain2` | Contrast: enterprises using AI, Spain and EU-27 | Output contract of the AI Market data product | Reuse allowed with acknowledgement. "Source: Eurostat" |
| Ministry of Science, Innovation and Universities, SIIU graduate Social Security affiliation | Complement, by degree | Download address (PC-Axis) | Reuse allowed citing "Origen de los datos: Ministerio de Ciencia, Innovación y Universidades" |

SIIU follows each graduating cohort for four years, so it always lags. It is always labelled with its cohort (currently 2019-2020, followed until 2024) and never shown as current data.

## How it is built

1. A scheduled job in Databricks calls the public APIs and stores the raw response in a landing Volume.
2. A pipeline reads the Volume and applies the source contract as expectations. Rows that fail go to quarantine with the reason; rows that pass go to Bronze.
3. Silver cleans and normalises. Gold is a star schema.
4. Metric views define each figure once. They feed an AI/BI dashboard and a Genie space.
5. Every pull request runs the checks in `90_deploy/ci`: naming convention, glossary, data contracts and the ten dimensions of each product card.

## Architecture

Strategic view: where the data comes from, what the product guarantees and who uses it.

```mermaid
flowchart LR
  subgraph S["Public sources"]
    INE["INE · EPA<br/>API, quarterly and annual"]
    EUR["Eurostat · edat_lfse_24<br/>API"]
  end
  subgraph P["Data product: employability"]
    C["Data contracts (ODCS)<br/>and product card (ODPS)"]
    Q["Quality gates<br/>and quarantine"]
    M["Metric views<br/>one definition per figure"]
  end
  subgraph U["Who uses it"]
    D["AI/BI dashboard"]
    G["Genie: questions in Spanish"]
    R["Report and public page"]
  end
  INE --> C
  EUR --> C
  C --> Q --> M
  M --> D
  M --> G
  M --> R
```

Technical view: how it runs in Databricks and how every change is checked.

```mermaid
flowchart LR
  subgraph GH["GitHub"]
    PR["Pull request"] --> CI["CI · 90_deploy/ci<br/>naming, glossary, contracts,<br/>product card, measures"]
  end
  CI -- "merge, then manual deploy:<br/>databricks bundle deploy" --> BUN["Bundle · 90_deploy/databricks.yml"]
  subgraph DBX["Databricks · Unity Catalog"]
    JOB["Job employability_ingest"]
    T1["ingest_sources"] --> VOL[("Volume landing<br/>raw response + manifest")]
    VOL --> PIPE["Declarative pipeline<br/>contract as expectations"]
    PIPE --> QU[("quarantine_*")]
    PIPE --> B[("Bronze · bronze_*")] --> SI[("Silver · silver_*")] --> GO[("Gold · dim_* / fct_*")]
    GO --> MV["Metric views · metric_*"]
    MV --> GEN["Genie"]
    MV --> DASH["AI/BI"]
    HK["housekeeping<br/>keeps last 13 good downloads"] -.-> VOL
    JOB --> T1
    JOB --> PIPE
    JOB --> MV
    JOB --> HK
  end
  BUN --> JOB
```

## Data model

Conceptual model: the business entities and how they relate.

```mermaid
erDiagram
  TERRITORY ||--o{ LABOUR_RATE_QUARTER : "where"
  EDUCATION_LEVEL ||--o{ LABOUR_RATE_QUARTER : "for which level"
  TERRITORY ||--o{ LABOUR_RATE_BY_FIELD_YEAR : "where"
  FIELD_OF_EDUCATION ||--o{ LABOUR_RATE_BY_FIELD_YEAR : "for which field"
  TERRITORY ||--o{ RECENT_GRADUATES_EMPLOYMENT_YEAR : "where"
  EDUCATION_LEVEL ||--o{ RECENT_GRADUATES_EMPLOYMENT_YEAR : "for which level"
  POPULATION_GROUP ||--o{ LABOUR_RATE_QUARTER : "sex and age group"
  POPULATION_GROUP ||--o{ LABOUR_RATE_BY_FIELD_YEAR : "sex and age group"
  POPULATION_GROUP ||--o{ RECENT_GRADUATES_EMPLOYMENT_YEAR : "sex, age and years since graduation"
```

Logical model: Gold tables in `data_product_employability`, with keys and main columns. Every fact also carries its lineage columns (frequency, target population, employment concept, value origin, derivation formula, cell status, citation and licence). The full list is in the output contract `10_product/employability/contracts/output_gold.odcs.yaml`, version 1.1.0, which the insurance product reads through its input port.

```mermaid
erDiagram
  dim_territory ||--o{ fct_labour_rates_quarterly : "territory_code"
  dim_education_level ||--o{ fct_labour_rates_quarterly : "education_level_code"
  dim_territory ||--o{ fct_labour_rates_by_field_annual : "territory_code"
  dim_field_of_education ||--o{ fct_labour_rates_by_field_annual : "field_of_education_code"
  dim_territory ||--o{ fct_recent_graduates_employment_annual : "territory_code"
  dim_education_level ||--o{ fct_recent_graduates_employment_annual : "education_level_code"
  dim_territory {
    string territory_code PK "Eurostat code"
    string territory_name
    string territory_es_name
    string ine_territory_code
  }
  dim_education_level {
    string education_level_code PK "ISCED 2011"
    string education_level_name
    string education_level_es_name
    string parent_education_level_code
  }
  dim_field_of_education {
    string field_of_education_code PK "ISCED-F 2013"
    string field_of_education_name
    string field_of_education_es_name
  }
  fct_labour_rates_quarterly {
    string indicator_code PK
    date period_start_date PK
    string territory_code PK,FK
    string sex_code PK
    string age_group_code PK
    string education_level_code PK,FK
    number rate_pct "INE EPA"
  }
  fct_labour_rates_by_field_annual {
    string year_code PK
    string territory_code PK,FK
    string sex_code PK
    string age_group_code PK
    string field_of_education_code PK,FK
    number activity_rate_pct "INE EPA"
    number unemployment_rate_pct "INE EPA"
    number employment_rate_pct "derived"
  }
  fct_recent_graduates_employment_annual {
    string year_code PK
    string territory_code PK,FK
    string sex_code PK
    string age_group_code PK
    string education_level_code PK,FK
    string years_since_graduation_code PK
    number employment_rate_pct "Eurostat edat_lfse_24"
  }
```

## Finding

**Spain is closing the gap with Europe in employment of recent graduates and already matches it in the use of AI by enterprises.**

Between 2022 and 2025, the employment rate of people aged 20 to 34 with higher education (ISCED levels 5 to 8) who graduated 1 to 3 years earlier rose in Spain from 82.5 % to 86.1 %, against 86.7 % and 86.9 % in the EU-27: the gap with Europe fell from 4.2 points to 0.8. Enterprises with 10 or more employees that use artificial intelligence went from 7.67 % in 2021 to 20.27 % in 2025 in Spain, and from 7.65 % to 19.95 % in the EU-27. Both figures rise at the same time, but that does not show that one causes the other. The useful question for universities and employers is which skills the enterprises that already use AI ask of recent graduates.

Source: Eurostat (`edat_lfse_24`; `isoc_eb_ai`, `isoc_eb_ain2`). In Spain the definition changes from 2022. Eurostat did not publish AI use for 2022. The AI figures are read through the output contract of the AI Market data product.

## Report

[Graduate employability in Spain, December 2026 (PDF, in Spanish)](10_product/employability/report/graduate_employability_report_2026.pdf). Every figure comes from the metric views above.

## Repository layout

| Folder | Contents |
|---|---|
| `00_policies` | Naming convention, schema policy and the ten dimensions every product card must declare |
| `01_glossary` | Shared glossary (English and Spanish) used by every product |
| `02_ai_inventory` | AI systems used in the prototypes, with their risk classification |
| `03_project` | Backlog, schedule (Gantt) and progress of each product |
| `10_product` | One folder per data product: product card (ODPS), contracts (ODCS), pipelines and metric views |
| `90_deploy` | Declarative Automation Bundles and the CI checks |

## Standards

- Data contracts: Open Data Contract Standard (ODCS) v3.
- Product cards: Open Data Product Standard (ODPS).

## Licence

Code and documentation in this repository: [MIT](LICENSE). The data keep the licence of each source, listed above.
