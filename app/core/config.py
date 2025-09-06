import os
import yaml
from dotenv import load_dotenv

load_dotenv()

class Config:
    OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434")
    OLLAMA_MODELS = os.getenv("OLLAMA_MODELS", None)
    RAG_DB_PATH = os.getenv("RAG_DB_PATH", None)
    FAISS_INDEX_PATH = os.getenv("FAISS_INDEX_PATH", None)
    CLOUD_HOST = os.getenv("CLOUD_HOST", None)
    EMBEDDING_MODEL_PATH = os.getenv("EMBEDDING_MODEL_PATH", None)
    
def load_config():
    with open("data/config.yaml", "r", encoding="utf-8") as f:
        return yaml.safe_load(f)

def get_privacy_level(filename, config):
    for rule in config["privacy_rules"]:
        if filename.startswith(rule["pattern"].replace("*", "")):
            return rule["level"]
    return config.get("default_level", "private")
