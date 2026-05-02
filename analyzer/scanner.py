import sys
import os
import pandas as pd
from data_fetcher import fetch_historical_data
from indicators import apply_indicators, evaluate_signals

def main():
    print("=== Auto Trader: Stock Chart Analyzer ===")
    
    # Option to select market
    print("1. US Market (e.g., AAPL, TSLA)")
    print("2. KR Market (e.g., 005930, 035420)")
    choice = input("Select market (1 or 2): ").strip()
    
    if choice == '1':
        market = 'US'
        default_tickers = ['AAPL', 'MSFT', 'TSLA', 'NVDA']
    elif choice == '2':
        market = 'KR'
        default_tickers = ['005930', '035420', '000660', '035720'] # Samsung, Naver, SK Hynix, Kakao
    else:
        print("Invalid choice. Defaulting to US.")
        market = 'US'
        default_tickers = ['AAPL']

    custom_input = input(f"Enter tickers separated by comma (or press Enter to use defaults {default_tickers}): ").strip()
    
    if custom_input:
        tickers = [t.strip() for t in custom_input.split(',')]
    else:
        tickers = default_tickers

    print(f"\nStarting analysis for: {tickers} in {market} market...\n")

    results = []

    for ticker in tickers:
        print(f"--- Analyzing {ticker} ---")
        df = fetch_historical_data(ticker, market, days_back=365)
        
        if df.empty:
            print(f"Skipping {ticker} due to missing data.\n")
            continue
            
        df = apply_indicators(df)
        signals = evaluate_signals(df)
        
        print(f"Latest Close Price: {signals.get('Latest_Close')}")
        print(f"MA Crossover (20/50): {signals.get('MA_Cross')}")
        print(f"RSI (14): {signals.get('RSI')}")
        print(f"MACD: {signals.get('MACD')}")
        print(f"Overall Consensus: {signals.get('Overall')}")
        
        # Save individual ticker data to CSV
        raw_output = f"{ticker}_data.csv"
        df.to_csv(raw_output)
        print(f"(Raw data saved to {raw_output})")
        
        print("-" * 30 + "\n")
        
        # Store results for potential future use (like saving to CSV)
        res = {'Ticker': ticker, 'Market': market, **signals}
        results.append(res)

    if results:
        results_df = pd.DataFrame(results)
        output_file = 'analysis_results.csv'
        results_df.to_csv(output_file, index=False, encoding='utf-8-sig')
        print(f"\n[Success] Analysis results saved to {output_file}")
        
    print("=== Analysis Complete ===")

if __name__ == "__main__":
    main()
