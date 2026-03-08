# MT5 Trading Symbols Endpoint
from typing import List
from fastapi import APIRouter
from .symbols_data import MT5_SYMBOLS, get_symbol_categories

router = APIRouter()

@router.get("/symbols")
async def get_available_symbols():
    """Get all available trading symbols from MetaTrader 5"""
    categories = get_symbol_categories()
    
    return {
        "symbols": MT5_SYMBOLS,
        "total_count": len(MT5_SYMBOLS),
        "categories": {
            category: len(symbols) for category, symbols in categories.items()
        },
        "category_details": categories
    }

@router.get("/symbols/search")
async def search_symbols(q: str = ""):
    """Search symbols by query string"""
    if not q:
        return {"symbols": MT5_SYMBOLS[:50]}  # Return first 50 if no query
    
    query = q.upper()
    matching_symbols = [
        symbol for symbol in MT5_SYMBOLS 
        if query in symbol.upper()
    ]
    
    return {
        "symbols": matching_symbols[:100],  # Limit to 100 results
        "total_matches": len(matching_symbols),
        "query": q
    }