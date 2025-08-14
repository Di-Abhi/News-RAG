import json, yaml, math
from datetime import datetime, timezone
from .indexer import HybridIndex

def load_registry(path="data/source_registry.yaml"):
    import os
    # Get the absolute path relative to the project root
    # When running from app directory, we need to go up one more level
    current_dir = os.path.dirname(os.path.abspath(__file__))  # services directory
    app_dir = os.path.dirname(current_dir)  # app directory
    project_root = os.path.dirname(app_dir)  # project root
    full_path = os.path.join(project_root, path)
    # Normalize path separators for Windows
    full_path = os.path.normpath(full_path)
    with open(full_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)

def recency_boost(published_iso):
    try:
        pub = datetime.fromisoformat(published_iso.replace("Z","+00:00"))
        days = (datetime.now(timezone.utc) - pub).days
        return math.exp(-days/7.0)
    except Exception:
        return 0.5

def load_samples(idx: HybridIndex, registry):
    items = []
    import os
    # Get the absolute path relative to the project root
    # When running from app directory, we need to go up one more level
    current_dir = os.path.dirname(os.path.abspath(__file__))  # services directory
    app_dir = os.path.dirname(current_dir)  # app directory
    project_root = os.path.dirname(app_dir)  # project root
    full_path = os.path.join(project_root, "data/samples/articles.jsonl")
    # Normalize path separators for Windows
    full_path = os.path.normpath(full_path)
    with open(full_path, "r", encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            rb = recency_boost(r.get("published_utc",""))
            prior = registry["domains"].get(r["source_domain"], registry["defaults"]).get("factual", 0.6)
            r["recency_boost"] = rb
            r["source_prior"]  = prior
            items.append(r)
    idx.add_batch(items)
