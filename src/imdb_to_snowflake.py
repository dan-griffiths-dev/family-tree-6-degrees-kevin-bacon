import os
import requests
import pandas as pd
import snowflake.connector
from snowflake.connector.pandas_tools import write_pandas

# Configuration
SNOWFLAKE_USER = os.getenv("SNOWFLAKE_USER")
SNOWFLAKE_PASSWORD = os.getenv("SNOWFLAKE_PASSWORD")
SNOWFLAKE_ACCOUNT = os.getenv("SNOWFLAKE_ACCOUNT") # e.g., "xy12345.us-east-1"
DB_NAME = "IMDB_ANALYTICS"
SCHEMA_NAME = "BRONZE_RAW"
WAREHOUSE = "IMDB_INGEST_WH"

IMDB_FILES = {
    "title.basics.tsv.gz": "RAW_TITLE_BASICS",
    "name.basics.tsv.gz": "RAW_NAME_BASICS",
    "title.principals.tsv.gz": "RAW_TITLE_PRINCIPALS"
}

def stream_to_snowflake():
    # Establish Snowflake Connection
    ctx = snowflake.connector.connect(
        user=SNOWFLAKE_USER,
        password=SNOWFLAKE_PASSWORD,
        account=SNOWFLAKE_ACCOUNT,
        warehouse=WAREHOUSE,
        database=DB_NAME,
        schema=SCHEMA_NAME
    )
    
    for file_name, table_name in IMDB_FILES.items():
        url = f"https://datasets.imdbws.com/{file_name}"
        print(f"Streaming {file_name} directly to Snowflake table {table_name}...")
        
        # Read compressed TSV from URL directly into Pandas in chunks
        # This keeps container memory footprint flat (approx 200MB)
        chunk_iter = pd.read_csv(
            url, 
            sep='\t', 
            compression='gzip', 
            chunksize=100000, # Load 100k rows at a time
            na_values='\\N',  # Map IMDb nulls to Pandas NaN
            low_memory=False,
            dtype=str         # Keep all landing data as string (Bronze philosophy)
        )
        
        # Stream chunks directly into Snowflake
        for i, chunk in enumerate(chunk_iter):
            # Normalize column names to uppercase for Snowflake standard
            chunk.columns = [col.upper() for col in chunk.columns]
            
            # Write pandas chunk directly to Snowflake internal staging
            success, nchunks, nrows, _ = write_pandas(
                conn=ctx,
                df=chunk,
                table_name=table_name,
                database=DB_NAME,
                schema=SCHEMA_NAME,
                auto_create_table=True # Automatically builds table if it doesn't exist
            )
            print(f"Chunk {i+1}: Successfully loaded {nrows} rows.")
            
    ctx.close()
    print("Ingestion complete.")

if __name__ == "__main__":
    stream_to_snowflake()