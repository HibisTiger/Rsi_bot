import yfinance as yf
import pandas as pd
import FinanceDataReader as fdr
from datetime import datetime, timedelta

_kr_cache = None
_kr_names_cache = {}

def get_kr_universe():
    global _kr_cache, _kr_names_cache
    if _kr_cache is None:
        print("Fetching KRX ticker list...")
        try:
            df = fdr.StockListing('KRX')
            _kr_cache = df['Code'].tolist()
            _kr_names_cache = dict(zip(df['Code'], df['Name']))
        except Exception as e:
            print(f"Error fetching KRX list: {e}")
            _kr_cache = []
            _kr_names_cache = {}
    return _kr_cache, _kr_names_cache

_us_cache = None
def get_us_universe():
    global _us_cache
    if _us_cache is None:
        print("Fetching S&P500 ticker list...")
        try:
            df = fdr.StockListing('S&P500')
            _us_cache = df['Symbol'].tolist()
        except Exception as e:
            print(f"Error fetching S&P500 list: {e}")
            _us_cache = []
    return _us_cache

def get_ticker_symbol(ticker: str, market: str) -> str:
    market = market.upper()
    if market == 'KR':
        if ticker.isdigit() and len(ticker) == 6:
            return f"{ticker}.KS"
        return ticker
    return ticker

def fetch_historical_data(ticker: str, market: str, days_back: int = 59, interval: str = "1d") -> pd.DataFrame:
    """
    Fetch historical data for a given ticker.
    Supports intervals like '1d', '30m'. Note: '30m' max days_back is 60.
    """
    symbol = get_ticker_symbol(ticker, market)
    
    end_date = datetime.now()
    start_date = end_date - timedelta(days=days_back)
    
    try:
        data = yf.download(symbol, start=start_date.strftime('%Y-%m-%d'), end=end_date.strftime('%Y-%m-%d'), interval=interval, progress=False)
        if isinstance(data.columns, pd.MultiIndex):
            data.columns = data.columns.droplevel(1)
        if data.empty:
            return pd.DataFrame()
        return data
    except Exception as e:
        print(f"Error fetching data for {symbol}: {e}")
        return pd.DataFrame()

