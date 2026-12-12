# Detección de lavado de activos con GNN y un agente LLM

> En construcción. Proyecto de portafolio: detectar redes de lavado de activos
> (anillos, cuentas puente, transferencias fraccionadas) con redes neuronales de grafos,
> y generar con un agente LLM un reporte de investigación para el analista de cumplimiento.

## Estado

| Semana | Fase | Estado |
| --- | --- | --- |
| 1 | Grafos y NetworkX | En curso |
| 2–3 | Teoría de GNN y PyG | Pendiente |
| 4–5 | Datos, EDA y baseline XGBoost | Pendiente |
| 6–8 | GNN y armado de casos | Pendiente |
| 9–10 | Agente LLM | Pendiente |
| 11–13 | API, dashboard, Docker | Pendiente |

## Datos

[IBM Transactions for Anti-Money Laundering (Kaggle)](https://www.kaggle.com/datasets/ealtman2019/ibm-transactions-for-anti-money-laundering-aml):
transacciones sintéticas etiquetadas, generadas por IBM con un simulador multiagente.
Se usa primero la variante **HI-Small** (~5 M de transacciones, ~0,1 % de lavado).

## Cómo correrlo

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m src.data.download     # requiere ~/.kaggle/kaggle.json
python -m src.data.load         # CSV -> Parquet en data/processed/
jupyter notebook notebooks/00_grafos.ipynb
pytest
```

## Estructura

```
src/data/       descarga y limpieza
src/features/   variables de grafo (baseline)
src/models/     XGBoost y GNN
src/cases/      armado de casos sospechosos
src/agent/      agente LLM y reportes
src/api/        FastAPI
dashboard/      Streamlit
notebooks/      exploración
tests/          pruebas
```

## Referencias

- Altman et al. (2023). *Realistic Synthetic Financial Transactions for Anti-Money Laundering Models.* NeurIPS.
- Egressy et al. (2024). *Provably Powerful Graph Neural Networks for Directed Multigraphs.* AAAI.
