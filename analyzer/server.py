from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from apscheduler.schedulers.background import BackgroundScheduler
import pandas as pd
import os
import datetime

from analyzer.data_fetcher import fetch_historical_data, get_kr_universe, get_us_universe
from analyzer.indicators import apply_indicators, evaluate_signals

app = FastAPI(title="Auto Trader Daemon")

# Mount static directory
static_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "static")
os.makedirs(static_dir, exist_ok=True)
app.mount("/static", StaticFiles(directory=static_dir), name="static")

# Global state
class ScannerState:
    settings = {
        "market": "US",
        "target_rsi": 30.0,
        "sma_short": 20,
        "sma_long": 50,
        "rsi_len": 14,
        "is_running": False
    }
    last_scan_time = None
    latest_results = []

state = ScannerState()
scheduler = BackgroundScheduler()
scheduler.start()

class SettingsUpdate(BaseModel):
    market: str
    target_rsi: float
    sma_short: int
    sma_long: int
    rsi_len: int

@app.get("/")
async def root():
    return FileResponse(os.path.join(static_dir, "index.html"))

@app.post("/api/settings")
async def update_settings(settings: SettingsUpdate):
    state.settings.update(settings.dict())
    return {"status": "success", "settings": state.settings}

@app.post("/api/start")
async def start_scanner(background_tasks: BackgroundTasks):
    state.settings["is_running"] = True
    # Trigger an immediate scan in background, then schedule every 30m
    background_tasks.add_task(perform_scan)
    
    if scheduler.get_job('scanner_job'):
        scheduler.remove_job('scanner_job')
    scheduler.add_job(perform_scan, 'interval', minutes=30, id='scanner_job')
    
    return {"status": "success", "message": "Scanner started"}

@app.post("/api/stop")
async def stop_scanner():
    state.settings["is_running"] = False
    if scheduler.get_job('scanner_job'):
        scheduler.remove_job('scanner_job')
    return {"status": "success"}

@app.get("/api/status")
async def get_status():
    return {
        "settings": state.settings,
        "last_scan_time": state.last_scan_time,
        "results": state.latest_results
    }

def perform_scan():
    if not state.settings["is_running"]:
        return
        
    print(f"[{datetime.datetime.now()}] Starting background scan...")
    market = state.settings["market"].upper()
    
    if market == 'KR':
        universe, kr_names = get_kr_universe()
    else:
        universe = get_us_universe()
        kr_names = {}
        
    settings = state.settings
    found_stocks = []
    
    for ticker in universe:
        try:
            # 1st pass: 30m interval
            df_30m = fetch_historical_data(ticker, market, days_back=7, interval="30m")
            if df_30m.empty: continue
            
            df_30m = apply_indicators(df_30m, sma_short=settings['sma_short'], sma_long=settings['sma_long'], rsi_len=settings['rsi_len'])
            sig_30m = evaluate_signals(df_30m, target_rsi=settings['target_rsi'], sma_short=settings['sma_short'], sma_long=settings['sma_long'], rsi_len=settings['rsi_len'])
            
            rsi_col = f"RSI_{settings['rsi_len']}"
            if df_30m.empty or pd.isna(df_30m.iloc[-1][rsi_col]): continue
            current_rsi = df_30m.iloc[-1][rsi_col]
            
            # We always do the daily verification so we can rank all 40 stocks.
            df_1d = fetch_historical_data(ticker, market, days_back=365, interval="1d")
            if df_1d.empty: continue
            
            df_1d = apply_indicators(df_1d, sma_short=settings['sma_short'], sma_long=settings['sma_long'], rsi_len=settings['rsi_len'])
            sig_1d = evaluate_signals(df_1d, target_rsi=settings['target_rsi'], sma_short=settings['sma_short'], sma_long=settings['sma_long'], rsi_len=settings['rsi_len'])
            
            final_score = sig_1d['Score'] + sig_30m['Score']
            sig_1d_cleaned = {k: ("N/A" if str(v) == "nan" else v) for k, v in sig_1d.items()}
            
            display_name = ticker
            if market == 'KR' and ticker in kr_names:
                display_name = f"{kr_names[ticker]} ({ticker})"
            
            found_stocks.append({
                "Ticker": display_name,
                "Market": market,
                "Score": final_score,
                "30m_RSI": round(current_rsi, 2),
                **sig_1d_cleaned
            })
        except Exception as e:
            print(f"Error processing {ticker}: {e}")
            
    # Sort by Score descending and take Top 10
    found_stocks.sort(key=lambda x: x['Score'], reverse=True)
    top_10 = found_stocks[:10]
    
    state.latest_results = top_10
    state.last_scan_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{datetime.datetime.now()}] Scan complete. Found {len(top_10)} top candidates.")
