import pandas as pd
import pandas_ta as ta

def apply_indicators(df: pd.DataFrame, 
                     sma_short: int = 20, 
                     sma_long: int = 50, 
                     rsi_len: int = 14,
                     macd_fast: int = 12,
                     macd_slow: int = 26,
                     macd_sig: int = 9) -> pd.DataFrame:
    """
    Apply Moving Average, RSI, and MACD indicators to the dataframe with custom parameters.
    """
    if df.empty or 'Close' not in df.columns:
        return df

    close_series = df['Close']
    if isinstance(close_series, pd.DataFrame):
        close_series = close_series.iloc[:, 0]

    # Moving Averages
    df[f'SMA_{sma_short}'] = ta.sma(close_series, length=sma_short)
    df[f'SMA_{sma_long}'] = ta.sma(close_series, length=sma_long)

    # RSI
    df[f'RSI_{rsi_len}'] = ta.rsi(close_series, length=rsi_len)

    # MACD
    macd = ta.macd(close_series, fast=macd_fast, slow=macd_slow, signal=macd_sig)
    if macd is not None:
        df = pd.concat([df, macd], axis=1)

    return df

def evaluate_signals(df: pd.DataFrame, 
                     target_rsi: float = 30.0,
                     sma_short: int = 20, 
                     sma_long: int = 50, 
                     rsi_len: int = 14) -> dict:
    """
    Evaluate the latest row of data to determine buy/sell signals and compute a Rank Score.
    The primary driver is RSI closeness to `target_rsi`.
    """
    if df.empty or len(df) < max(sma_long, rsi_len, 26):
        return {"Signal": "INSUFFICIENT DATA", "Score": -999}

    latest = df.iloc[-1]
    prev = df.iloc[-2]

    signals = {}
    score = 0.0
    
    macd_col = [c for c in df.columns if c.startswith('MACD_') and len(c.split('_')) == 4]
    macds_col = [c for c in df.columns if c.startswith('MACDs_') and len(c.split('_')) == 4]
    
    # 1. Moving Average Crossover Signal
    sma_s = f'SMA_{sma_short}'
    sma_l = f'SMA_{sma_long}'
    if pd.notna(latest[sma_s]) and pd.notna(latest[sma_l]):
        if prev[sma_s] <= prev[sma_l] and latest[sma_s] > latest[sma_l]:
            signals['MA_Cross'] = "BUY (Golden Cross)"
            score += 2
        elif prev[sma_s] >= prev[sma_l] and latest[sma_s] < latest[sma_l]:
            signals['MA_Cross'] = "SELL (Death Cross)"
            score -= 2
        else:
            signals['MA_Cross'] = "NEUTRAL"
    else:
        signals['MA_Cross'] = "N/A"

    # 2. RSI Signal
    rsi_col = f'RSI_{rsi_len}'
    rsi_val = latest[rsi_col] if pd.notna(latest[rsi_col]) else None
    
    if rsi_val is not None:
        if rsi_val <= target_rsi:
            signals['RSI'] = f"BUY (RSI {rsi_val:.1f} <= {target_rsi})"
            # High score for being much lower than target RSI
            score += (target_rsi - rsi_val) * 1.5 + 5
        elif rsi_val > 70:
            signals['RSI'] = "SELL (Overbought)"
            score -= 5
        else:
            signals['RSI'] = f"NEUTRAL ({rsi_val:.1f})"
            # Small bonus if it's getting close to target RSI
            if rsi_val <= target_rsi + 10:
                score += (target_rsi + 10 - rsi_val) * 0.5
    else:
        signals['RSI'] = "N/A"

    # 3. MACD Signal
    if macd_col and macds_col:
        m_col, s_col = macd_col[0], macds_col[0]
        if pd.notna(latest[m_col]) and pd.notna(latest[s_col]):
            if prev[m_col] <= prev[s_col] and latest[m_col] > latest[s_col]:
                signals['MACD'] = "BUY (MACD Cross Up)"
                score += 3
            elif prev[m_col] >= prev[s_col] and latest[m_col] < latest[s_col]:
                signals['MACD'] = "SELL (MACD Cross Down)"
                score -= 3
            else:
                signals['MACD'] = "NEUTRAL"
    else:
        signals['MACD'] = "N/A"

    # Overall Summary Logic
    if score >= 5:
        signals['Overall'] = "BULLISH"
    elif score <= -3:
        signals['Overall'] = "BEARISH"
    else:
        signals['Overall'] = "NEUTRAL"

    close_price = latest['Close']
    if isinstance(close_price, pd.Series):
        close_price = close_price.iloc[0]
        
    signals['Latest_Close'] = round(close_price, 2)
    signals['Score'] = round(score, 2)
    
    return signals
