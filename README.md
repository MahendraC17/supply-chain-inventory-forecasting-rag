# NorthStar – Demand-Driven Inventory Advisor

An end-to-end inventory intelligence application combining demand forecasting, inventory recommendations and a RAG-powered analytics assistant.

NorthStar aims to improve inventory planning by connecting historical sales, stock availability and product information to generate actionable insights.

Key capabilities:

- Demand Forecasting: Predicts future product demand using historical sales patterns and machine learning.

- Inventory Recommendations: Generates SKU–warehouse-level replenishment recommendations based on forecast demand, stock levels and operational constraints.

- RAG Analytics Assistant: Enables users to interact with business data through natural-language questions, combining document retrieval and SQL-based analytics.

- Automated Pipeline: Orchestrates data ingestion, database operations, forecasting, inventory recommendations and application deployment.

## Prerequisites

Install the following:

- Git
- Python 3.12
- uv
- Docker Desktop

## Installation

**1. Clone repository**

```bash
git clone https://github.com/MahendraC17/supply-chain-inventory-forecasting-rag.git
cd supply-chain-inventory-forecasting-rag
```

**2. Environment variables**

- will be shared.

**3. Install dependencies**

```bash 
uv sync --locked
```

## Running the Project

Run the complete project:

```bash
uv run --locked python run.py --setup-data
```

This automatically:

1. Starts the PostgreSQL Docker container.
2. Initialises the database and creates the required tables and views.
3. Loads and cleans the source CSV datasets.
4. Generates demand forecasts.
5. Calculates inventory recommendations.
6. Launches the Streamlit app.

**Subsequent executions**

Once the initial setup is complete, run:

```bash
uv run --locked python run.py
```

This reuses the existing database and executes the forecasting, inventory recommendation and application stages without reloading the source CSVs.

## Application

Once started, Streamlit displays the local application URL in the terminal, typically:

```text
http://localhost:8501
```