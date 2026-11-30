# DECISION_LOG.md

|  | Decision | Alternatives rejected | Why (evidence) |
|---|---|---|---|
| 1 | Use XGBoost for demand forecasting. | Seasonal Naive; four-week average as the final model. | XGBoost achieved 18.42% WAPE compared with 19.10% for Seasonal Naive across seven rolling validation origins. The improvement was modest. |
| 2 | Use hybrid FAISS and BM25 retrieval with Reciprocal Rank Fusion. | Dense vector search alone; keyword search alone. | Combines semantic matching with exact keyword and product-term matching. |
| 3 | Use BGE embeddings for document indexing. | Paid hosted embedding services; other embedding models. | Provides locally generated embeddings using an open-source model, complying with the challenge constraints. |
| 4 | Implement query routing for document, SQL and forecast questions. | Sending every question through document retrieval or SQL. | Different questions require different data sources and tools. Routing directs each query to the appropriate source for more relevant and grounded answers. |
| 5 | Restrict assistant SQL access to validated, read-only SELECT queries. | Unrestricted SQL execution; write-enabled queries. | SQLGlot validation, table allowlisting, read-only execution, a 15-second timeout and a 500-row limit reduce query and data-modification risks. |