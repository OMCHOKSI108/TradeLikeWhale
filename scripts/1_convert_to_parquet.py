#!/usr/bin/env python3
"""
High-performance CSV to Parquet conversion script using DuckDB.
Converts all CSV files in directory tree to Parquet format with SNAPPY compression.
"""

import os
import sys
import duckdb
from pathlib import Path
from tqdm import tqdm
import time
from typing import List, Tuple
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Configuration
IGNORE_FOLDERS = {'.git', 'venv', 'env', '__pycache__', 'scripts', 'parquet_data', '.vscode', '.idea'}
OUTPUT_FOLDER = 'parquet_data'
PARQUET_CODEC = 'SNAPPY'

def setup_duckdb():
    """Initialize DuckDB with optimal settings for Parquet conversion."""
    conn = duckdb.connect()
    
    # Configure DuckDB for performance
    conn.execute(f"""
        SET memory_limit='2GB';
        SET threads=4;
        SET enable_progress_bar=false;
    """)
    
    return conn

def should_ignore_path(path: Path) -> bool:
    """Check if path should be ignored based on folder names."""
    return any(part in IGNORE_FOLDERS for part in path.parts)

def find_csv_files(root_dir: Path) -> List[Path]:
    """Find all CSV files in directory tree, excluding ignored folders."""
    csv_files = []
    
    for csv_path in root_dir.rglob('*.csv'):
        if not should_ignore_path(csv_path.parent):
            csv_files.append(csv_path)
    
    return sorted(csv_files)

def get_output_path(csv_path: Path, root_dir: Path) -> Path:
    """Generate output Parquet path maintaining directory structure."""
    relative_path = csv_path.relative_to(root_dir)
    parquet_path = Path(OUTPUT_FOLDER) / relative_path.with_suffix('.parquet')
    return parquet_path

def convert_csv_to_parquet(conn: duckdb.DuckDBPyConnection, csv_path: Path, parquet_path: Path) -> Tuple[bool, str]:
    """Convert a single CSV file to Parquet format."""
    try:
        # Create output directory if it doesn't exist
        parquet_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Use DuckDB to convert CSV to Parquet
        conn.execute(f"""
            COPY (
                SELECT * 
                FROM read_csv('{csv_path}', 
                    auto_detect=true,
                    ignore_errors=true,
                    sample_size=-1
                )
            ) TO '{parquet_path}' 
            (FORMAT PARQUET, CODEC '{PARQUET_CODEC}')
        """)
        
        return True, f"Converted: {csv_path} -> {parquet_path}"
        
    except Exception as e:
        return False, f"Error converting {csv_path}: {str(e)}"

def get_file_size_info(file_path: Path) -> int:
    """Get file size in bytes."""
    try:
        return file_path.stat().st_size
    except FileNotFoundError:
        return 0

def main():
    """Main conversion function."""
    start_time = time.time()
    root_dir = Path.cwd()
    
    logger.info(f"Starting CSV to Parquet conversion in: {root_dir}")
    logger.info(f"Ignoring folders: {', '.join(sorted(IGNORE_FOLDERS))}")
    
    # Find all CSV files
    csv_files = find_csv_files(root_dir)
    total_files = len(csv_files)
    
    if total_files == 0:
        logger.warning("No CSV files found to convert.")
        return
    
    logger.info(f"Found {total_files} CSV files to convert")
    
    # Initialize DuckDB
    conn = setup_duckdb()
    
    # Track conversion statistics
    successful_conversions = 0
    failed_conversions = 0
    total_csv_size = 0
    total_parquet_size = 0
    
    # Convert files with progress bar
    with tqdm(total=total_files, desc="Converting CSV to Parquet", unit="files") as pbar:
        for csv_path in csv_files:
            parquet_path = get_output_path(csv_path, root_dir)
            
            # Get original file size
            csv_size = get_file_size_info(csv_path)
            total_csv_size += csv_size
            
            # Convert file
            success, message = convert_csv_to_parquet(conn, csv_path, parquet_path)
            
            if success:
                successful_conversions += 1
                parquet_size = get_file_size_info(parquet_path)
                total_parquet_size += parquet_size
            else:
                failed_conversions += 1
                logger.error(message)
            
            pbar.update(1)
            pbar.set_postfix({
                'Success': successful_conversions,
                'Failed': failed_conversions
            })
    
    # Close connection
    conn.close()
    
    # Calculate compression statistics
    compression_ratio = ((total_csv_size - total_parquet_size) / total_csv_size * 100) if total_csv_size > 0 else 0
    space_saved = total_csv_size - total_parquet_size
    
    # Print summary
    end_time = time.time()
    duration = end_time - start_time
    
    logger.info("=" * 60)
    logger.info("CONVERSION SUMMARY")
    logger.info("=" * 60)
    logger.info(f"Total files processed: {total_files}")
    logger.info(f"Successful conversions: {successful_conversions}")
    logger.info(f"Failed conversions: {failed_conversions}")
    logger.info(f"Success rate: {(successful_conversions/total_files*100):.1f}%")
    logger.info(f"Total CSV size: {total_csv_size / (1024**2):.1f} MB")
    logger.info(f"Total Parquet size: {total_parquet_size / (1024**2):.1f} MB")
    logger.info(f"Space saved: {space_saved / (1024**2):.1f} MB")
    logger.info(f"Compression ratio: {compression_ratio:.1f}%")
    logger.info(f"Processing time: {duration:.1f} seconds")
    logger.info(f"Output directory: {Path(OUTPUT_FOLDER).absolute()}")
    logger.info("=" * 60)
    
    if failed_conversions > 0:
        logger.warning(f"{failed_conversions} files failed to convert. Check logs for details.")
        sys.exit(1)
    else:
        logger.info("All files converted successfully!")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        logger.info("Conversion interrupted by user.")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}")
        sys.exit(1)
