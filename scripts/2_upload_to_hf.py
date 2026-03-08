#!/usr/bin/env python3
"""
Upload Parquet data to Hugging Face Dataset repository.
Creates a private dataset and uploads all Parquet files efficiently.
"""

import os
import sys
import time
import logging
from pathlib import Path

from dotenv import load_dotenv
from huggingface_hub import HfApi
from huggingface_hub.utils import RepositoryNotFoundError

# -----------------------------------------------------------------------------
# Logging
# -----------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

# -----------------------------------------------------------------------------
# Config
# -----------------------------------------------------------------------------
# Configuration
PARQUET_FOLDER = 'parquet_data'
DATASET_NAME = 'forex-cloud-data-lake'

# -----------------------------------------------------------------------------
# Environment
# -----------------------------------------------------------------------------
def load_environment():
    """Load HF credentials from .env."""
    load_dotenv()

    hf_token = os.getenv("HF_TOKEN")
    hf_username = os.getenv("HF_USERNAME")

    if not hf_token:
        logger.error("HF_TOKEN not found in .env")
        sys.exit(1)

    if not hf_username:
        logger.error("HF_USERNAME not found in .env")
        sys.exit(1)

    # enforce lowercase username (HF requirement)
    hf_username = hf_username.lower()

    return hf_token, hf_username


# -----------------------------------------------------------------------------
# Parquet validation
# -----------------------------------------------------------------------------
def verify_parquet_folder():
    """Ensure parquet folder exists and contains files."""
    parquet_path = Path(PARQUET_FOLDER)

    if not parquet_path.exists():
        logger.error(f"Folder '{PARQUET_FOLDER}' not found.")
        sys.exit(1)

    parquet_files = list(parquet_path.rglob("*.parquet"))

    if not parquet_files:
        logger.error("No .parquet files found.")
        sys.exit(1)

    total_size = sum(f.stat().st_size for f in parquet_files)

    logger.info(f"Found {len(parquet_files)} Parquet files")
    logger.info(f"Total size: {total_size / (1024**2):.1f} MB")

    return parquet_files


# -----------------------------------------------------------------------------
# Repo creation
# -----------------------------------------------------------------------------
def create_dataset_if_not_exists(api: HfApi, repo_id: str):
    """Create dataset repo if missing."""
    try:
        api.repo_info(repo_id=repo_id, repo_type="dataset")
        logger.info(f"Dataset repository '{repo_id}' already exists")
        return

    except RepositoryNotFoundError:
        logger.info(f"Creating dataset repository: '{repo_id}'")

        api.create_repo(
            repo_id=repo_id,
            repo_type="dataset",
            private=True,
            exist_ok=True,
        )

        logger.info("Repository created successfully.")


# -----------------------------------------------------------------------------
# Upload
# -----------------------------------------------------------------------------
def upload_parquet_files(api: HfApi, repo_id: str):
    """Upload parquet files with resume support."""
    logger.info(f"Uploading '{PARQUET_FOLDER}' → '{repo_id}'")
    logger.info("Large upload may take time…")

    start = time.time()

    api.upload_folder(
        folder_path=PARQUET_FOLDER,
        repo_id=repo_id,
        repo_type="dataset",
        commit_message="Upload Parquet dataset",
        allow_patterns=["*.parquet"],
        ignore_patterns=["*.git*", "__pycache__", "*.pyc", ".*"],
    )

    duration = time.time() - start

    logger.info("=" * 60)
    logger.info("UPLOAD COMPLETE")
    logger.info(f"Duration: {duration:.1f} sec")
    logger.info(f"URL: https://huggingface.co/datasets/{repo_id}")
    logger.info("=" * 60)


# -----------------------------------------------------------------------------
# Verification
# -----------------------------------------------------------------------------
def verify_upload(api: HfApi, repo_id: str, expected_files: list):
    """Check uploaded file count."""
    logger.info("Verifying upload…")

    repo_files = api.list_repo_files(repo_id=repo_id, repo_type="dataset")
    uploaded = [f for f in repo_files if f.endswith(".parquet")]

    logger.info(f"Expected files: {len(expected_files)}")
    logger.info(f"Uploaded files: {len(uploaded)}")

    if len(uploaded) == len(expected_files):
        logger.info("All files uploaded successfully ✅")
        return True

    logger.warning("File count mismatch ⚠️")
    return False


# -----------------------------------------------------------------------------
# Main
# -----------------------------------------------------------------------------
def main():
    logger.info("Starting Hugging Face Dataset Upload")

    hf_token, hf_username = load_environment()
    parquet_files = verify_parquet_folder()

    api = HfApi(token=hf_token)
    repo_id = f"{hf_username}/{DATASET_NAME}"

    create_dataset_if_not_exists(api, repo_id)
    upload_parquet_files(api, repo_id)

    if verify_upload(api, repo_id, parquet_files):
        logger.info("Upload finished successfully 🎉")
    else:
        logger.warning("Upload finished with warnings.")


# -----------------------------------------------------------------------------
if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        logger.info("Interrupted by user.")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        sys.exit(1)
