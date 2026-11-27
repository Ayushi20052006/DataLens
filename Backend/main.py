from fastapi import FastAPI, UploadFile, File
from pydantic import BaseModel
from typing import List, Tuple, Optional
# Import our graph engine
from graph_engine import build_graph
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import pandas as pd
import io

from analyzer import analyze
from sql_engine import run_query

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://data-lens-sepia.vercel.app",
        "http://localhost:5173",
    ],
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory store for the uploaded dataframe
df_store = {}

@app.get("/")
def root():
    return {"message": "DataLens API is running"}

@app.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    content = await file.read()
    if file.filename.endswith(".csv"):
        df = pd.read_csv(io.BytesIO(content))
    elif file.filename.endswith((".xlsx", ".xls")):
        df = pd.read_excel(io.BytesIO(content))
    else:
        return {"error": "Unsupported file type"}
    
    df_store["current"] = df
    df_store["filename"] = file.filename
    return {
        "analysis": analyze(df),
        "preview": {
            "columns": df.columns.tolist(),
            "rows": df.head(10).fillna("N/A").to_dict(orient="records")
        }
    }

class QueryBody(BaseModel):
    sql: str

class GraphRequest(BaseModel):
    node_id_col: Optional[str] = None
    edge_cols: Optional[List[List[str]]] = None  # each inner list is [col_a, col_b]

@app.post("/query")
def run_sql(body: QueryBody):
    df = df_store.get("current")
    if df is None:
        return {"error": "No dataset loaded. Please upload a file first."}
    return run_query(df, body.sql)

@app.post("/graph")
def generate_graph(req: GraphRequest):
    df = df_store.get("current")
    if df is None:
        return {"error": "No dataset loaded. Please upload a file first."}
    # Build the graph using our helper
    node_col = req.node_id_col
    # edge_cols expected as list of [col_a, col_b]
    edge_cols = req.edge_cols if req.edge_cols else None
    # convert to list of tuples for the engine
    edge_tuples = [(pair[0], pair[1]) for pair in edge_cols] if edge_cols else None
    graph = build_graph(df, node_id_col=node_col, edge_cols=edge_tuples)
    return graph

def preview():
    df = df_store.get("current")
    if df is None:
        return {"error": "No dataset loaded"}
    return {
        "columns": df.columns.tolist(),
        "rows": df.head(10).fillna("N/A").to_dict(orient="records")
    }