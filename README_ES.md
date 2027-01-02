# data-product-employability

[English version](README.md)

Productos de datos abiertos construidos en Databricks Free Edition, con contratos de datos, puerta de calidad antes de Bronze, gobierno como código y metric views.

> **Prototipo.** Este repositorio es un prototipo público de manymetrics.ai. Usa solo estadísticas públicas y agregadas. No es una estadística oficial ni tiene relación con los organismos que publican los datos.

## Productos

| Carpeta | Producto | Pregunta que responde | Estado |
|---|---|---|---|
| `10_product/employability` | Empleabilidad de titulados | Cómo les va en el mercado laboral a las personas con estudios superiores en España, por nivel y campo de formación, y cómo está España frente a la UE | Construido (primera versión, enero de 2027) |

## Fuentes

Cada cifra se muestra con su periodo de referencia al lado.

| Fuente | Papel | Acceso | Licencia y cita |
|---|---|---|---|
| INE, Encuesta de Población Activa (EPA), tablas trimestrales 67562 y 67576 | Dato actual | API del INE | CC BY 4.0. "Fuente: INE" |
| INE, EPA variables de submuestra, tablas 65607 y 65618 | Detalle por campo de formación | API del INE | CC BY 4.0. "Fuente: INE" |
| Eurostat, `edat_lfse_24` | Comparación con la UE | API de Eurostat | Reutilización permitida citando la fuente. "Fuente: Eurostat" |
| Eurostat, `isoc_eb_ai` e `isoc_eb_ain2` | Contraste: empresas que usan IA, España y UE-27 | Contrato de salida del producto de datos AI Market | Reutilización permitida citando la fuente. "Fuente: Eurostat" |
| Ministerio de Ciencia, Innovación y Universidades, SIIU, afiliación a la Seguridad Social de los egresados | Complemento, por titulación | Dirección de descarga (PC-Axis) | Reutilización citando "Origen de los datos: Ministerio de Ciencia, Innovación y Universidades" |

SIIU sigue a cada promoción durante cuatro años, así que siempre va con retraso. Se muestra siempre con su promoción (ahora 2019-2020, seguida hasta 2024) y nunca como dato actual.

## Cómo se construye

1. Un trabajo programado en Databricks llama a las API públicas y guarda la respuesta tal cual en un Volume de llegada.
2. Un pipeline lee el Volume y aplica el contrato de la fuente como expectativas. Las filas que no pasan van a cuarentena con el motivo; las que pasan, a Bronze.
3. Silver limpia y normaliza. Gold es un modelo en estrella.
4. Las metric views definen cada cifra una sola vez. De ellas salen un panel AI/BI y un espacio Genie.
5. Cada pull request ejecuta las comprobaciones de `90_deploy/ci`: convención de nombres, glosario, contratos y las diez dimensiones de cada ficha de producto.

## Arquitectura

Vista estratégica: de dónde salen los datos, qué garantiza el producto y quién lo usa.

```mermaid
flowchart LR
  subgraph S["Fuentes públicas"]
    INE["INE · EPA<br/>API, trimestral y anual"]
    EUR["Eurostat · edat_lfse_24<br/>API"]
  end
  subgraph P["Producto de datos: employability"]
    C["Contratos de datos (ODCS)<br/>y ficha de producto (ODPS)"]
    Q["Controles de calidad<br/>y cuarentena"]
    M["Metric views<br/>una definición por cifra"]
  end
  subgraph U["Quién lo usa"]
    D["Panel AI/BI"]
    G["Genie: preguntas en español"]
    R["Informe y página pública"]
  end
  INE --> C
  EUR --> C
  C --> Q --> M
  M --> D
  M --> G
  M --> R
```

Vista técnica: cómo se ejecuta en Databricks y cómo se comprueba cada cambio.

```mermaid
flowchart LR
  subgraph GH["GitHub"]
    PR["Pull request"] --> CI["CI · 90_deploy/ci<br/>nombres, glosario, contratos,<br/>ficha, medidas"]
  end
  CI -- "merge y despliegue manual:<br/>databricks bundle deploy" --> BUN["Bundle · 90_deploy/databricks.yml"]
  subgraph DBX["Databricks · Unity Catalog"]
    JOB["Job employability_ingest"]
    T1["ingest_sources"] --> VOL[("Volume de llegada<br/>respuesta + manifiesto")]
    VOL --> PIPE["Pipeline declarativo<br/>contrato como expectations"]
    PIPE --> QU[("quarantine_*")]
    PIPE --> B[("Bronze · bronze_*")] --> SI[("Silver · silver_*")] --> GO[("Gold · dim_* / fct_*")]
    GO --> MV["Metric views · metric_*"]
    MV --> GEN["Genie"]
    MV --> DASH["AI/BI"]
    HK["housekeeping<br/>conserva 13 descargas buenas"] -.-> VOL
    JOB --> T1
    JOB --> PIPE
    JOB --> MV
    JOB --> HK
  end
  BUN --> JOB
```

## Modelo de datos

Modelo conceptual: las entidades de negocio y cómo se relacionan.

```mermaid
erDiagram
  TERRITORIO ||--o{ TASA_LABORAL_TRIMESTRAL : "dónde"
  NIVEL_EDUCATIVO ||--o{ TASA_LABORAL_TRIMESTRAL : "para qué nivel"
  TERRITORIO ||--o{ TASA_LABORAL_ANUAL_POR_CAMPO : "dónde"
  CAMPO_DE_ESTUDIO ||--o{ TASA_LABORAL_ANUAL_POR_CAMPO : "para qué campo"
  TERRITORIO ||--o{ EMPLEO_RECIEN_TITULADOS_ANUAL : "dónde"
  NIVEL_EDUCATIVO ||--o{ EMPLEO_RECIEN_TITULADOS_ANUAL : "para qué nivel"
  GRUPO_DE_POBLACION ||--o{ TASA_LABORAL_TRIMESTRAL : "sexo y edad"
  GRUPO_DE_POBLACION ||--o{ TASA_LABORAL_ANUAL_POR_CAMPO : "sexo y edad"
  GRUPO_DE_POBLACION ||--o{ EMPLEO_RECIEN_TITULADOS_ANUAL : "sexo, edad y años desde la titulación"
```

Modelo lógico: tablas Gold de `data_product_employability`, con claves y columnas principales. Cada tabla de hechos lleva además sus columnas de linaje (frecuencia, población, concepto de empleo, origen del valor, fórmula de derivación, estado de la celda, cita y licencia). La lista completa está en el contrato de salida `10_product/employability/contracts/output_gold.odcs.yaml`, versión 1.1.0, que el producto de seguros lee por su puerto de entrada.

```mermaid
erDiagram
  dim_territory ||--o{ fct_labour_rates_quarterly : "territory_code"
  dim_education_level ||--o{ fct_labour_rates_quarterly : "education_level_code"
  dim_territory ||--o{ fct_labour_rates_by_field_annual : "territory_code"
  dim_field_of_education ||--o{ fct_labour_rates_by_field_annual : "field_of_education_code"
  dim_territory ||--o{ fct_recent_graduates_employment_annual : "territory_code"
  dim_education_level ||--o{ fct_recent_graduates_employment_annual : "education_level_code"
  dim_territory {
    string territory_code PK "código Eurostat"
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
    number employment_rate_pct "derivada"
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

## Hallazgo

**España se acerca a Europa en empleo de titulados recientes y ya la iguala en uso de IA en las empresas.**

Entre 2022 y 2025, el empleo de las personas de 20 a 34 años con estudios superiores (niveles 5 a 8) tituladas hace 1 a 3 años pasó en España del 82,5 % al 86,1 %, frente al 86,7 % y el 86,9 % de la UE-27: la distancia con Europa bajó de 4,2 puntos a 0,8. Las empresas de 10 o más empleados que usan inteligencia artificial pasaron del 7,67 % en 2021 al 20,27 % en 2025 en España, y del 7,65 % al 19,95 % en la UE-27. Las dos cifras suben a la vez, pero eso no demuestra que una cause la otra. La pregunta útil para universidades y empresas es qué competencias piden a los recién titulados las empresas que ya usan IA.

Fuente: Eurostat (`edat_lfse_24`; `isoc_eb_ai`, `isoc_eb_ain2`). En España la definición cambia desde 2022. Eurostat no publicó el uso de IA en 2022. Las cifras de IA se leen a través del contrato de salida del producto de datos AI Market.

## Informe

[Empleabilidad con estudios superiores en España, diciembre de 2026 (PDF)](10_product/employability/report/graduate_employability_report_2026.pdf). Cada cifra sale de las metric views anteriores.

## Estructura

| Carpeta | Contenido |
|---|---|
| `00_policies` | Convención de nombres, política de esquema y las diez dimensiones que declara cada ficha |
| `01_glossary` | Glosario común (inglés y español) para todos los productos |
| `02_ai_inventory` | Sistemas de IA de los prototipos con su clasificación de riesgo |
| `03_project` | Backlog, cronograma (Gantt) y avance de cada producto |
| `10_product` | Una carpeta por producto: ficha (ODPS), contratos (ODCS), pipelines y metric views |
| `90_deploy` | Declarative Automation Bundles y comprobaciones de la CI |

## Estándares

- Contratos de datos: Open Data Contract Standard (ODCS) v3.
- Fichas de producto: Open Data Product Standard (ODPS).

## Licencia

Código y documentación de este repositorio: [MIT](LICENSE). Los datos mantienen la licencia de cada fuente, indicada arriba.
