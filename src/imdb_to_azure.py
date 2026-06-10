import os
import requests
from azure.storage.blob import BlobServiceClient

# Configuration
AZURE_CONNECTION_STRING = os.getenv("AZURE_STORAGE_CONNECTION_STRING")
CONTAINER_NAME = "stage-imdb-raw"
IMDB_FILES = [
    "title.basics.tsv.gz",      # Movies, TV shows, years, genres
    "name.basics.tsv.gz",       # Cast/crew names, birth/death years
    "title.principals.tsv.gz"   # The 50M+ row mapping table (Who worked on what)
]

def stream_imdb_to_azure():
    # Initialize Azure Client
    blob_service_client = BlobServiceClient.from_connection_string(AZURE_CONNECTION_STRING)
    container_client = blob_service_client.get_container_client(CONTAINER_NAME)
    
    if not container_client.exists():
        container_client.create_container()
        print(f"Created Azure Container: {CONTAINER_NAME}")

    for file_name in IMDB_FILES:
        imdb_url = f"https://datasets.imdbws.com/{file_name}"
        print(f"Starting stream for {file_name}...")
        
        # Stream the download from IMDb
        response = requests.get(imdb_url, stream=True)
        response.raise_for_status()
        
        # Connect to Azure Blob Destination
        blob_client = blob_service_client.get_blob_client(container=CONTAINER_NAME, blob=file_name)
        
        # Upload data in chunks directly to Azure
        def chunk_generator():
            for chunk in response.iter_content(chunk_size=4 * 1024 * 1024): # 4MB chunks
                yield chunk
                
        blob_client.upload_blob(chunk_generator(), overwrite=True)
        print(f"Successfully staged {file_name} in Azure Blob Storage.")

if __name__ == "__main__":
    stream_imdb_to_azure()