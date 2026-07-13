import os
import logging
import requests
from typing import List, Dict, Any
from dataclasses import dataclass
from datetime import datetime

# Configure professional logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

@dataclass
class StockData:
    ticker: str
    price_change: float
    percent_change: float
    is_up: bool

class MarketSurveillance:
    """An automated system for tracking equity movements and correlated news sentiment."""
    
    def __init__(self, ticker: str):
        self.ticker = ticker
        self.stock_api_key = os.getenv("ALPHA_VANTAGE_KEY", "YOUR_STOCK_API_KEY")
        self.news_api_key = os.getenv("NEWS_API_KEY", "YOUR_NEWS_API_KEY")
        
        self.endpoints = {
            "stock": "https://www.alphavantage.co/query",
            "news": "https://newsapi.org/v2/everything"
        }

    def fetch_market_delta(self) -> StockData:
        """Fetches the latest time series data and calculates dynamic price deltas."""
        params = {
            "function": "TIME_SERIES_DAILY",
            "symbol": self.ticker,
            "apikey": self.stock_api_key
        }
        
        logging.info(f"Connecting to Alpha Vantage for {self.ticker} market data...")
        response = requests.get(self.endpoints["stock"], params=params)
        response.raise_for_status()
        time_series = response.json().get("Time Series (Daily)", {})
        
        if not time_series:
            raise ValueError("Failed to retrieve time series data. Check API rate limits.")

        # Dynamically extract the last two trading days (bypasses weekend/holiday missing dates)
        trading_days = list(time_series.keys())[:2]
        latest_close = float(time_series[trading_days[0]]["4. close"])
        previous_close = float(time_series[trading_days[1]]["4. close"])
        
        price_diff = round(latest_close - previous_close, 2)
        percent_change = round((abs(price_diff) * 100) / previous_close, 2)
        
        return StockData(
            ticker=self.ticker,
            price_change=price_diff,
            percent_change=percent_change,
            is_up=price_diff >= 0
        )

    def fetch_correlated_news(self, limit: int = 3) -> List[Dict[str, Any]]:
        """Ingests recent news articles matching the equity ticker."""
        params = {
            "qInTitle": self.ticker,
            "apiKey": self.news_api_key,
            "from": str(datetime.now().date()),
            "language": "en",
            "sortBy": "publishedAt"
        }
        
        logging.info(f"Querying NewsAPI for correlated sentiment data...")
        response = requests.get(self.endpoints["news"], params=params)
        response.raise_for_status()
        
        return response.json().get("articles", [])[:limit]

    def execute_pipeline(self) -> None:
        """Executes the data pipeline and dispatches alerts."""
        try:
            market_data = self.fetch_market_delta()
            news_data = self.fetch_correlated_news(limit=3)
            
            trend_icon = "⬆️" if market_data.is_up else "⬇️"
            logging.info(f"Market Analysis Complete. {self.ticker} is {trend_icon} {market_data.percent_change}%")
            
            # Format and output the alert payload
            print(f"\n--- 📈 {self.ticker} MARKET ALERT ---")
            for article in news_data:
                print(f"{self.ticker} {trend_icon} {market_data.percent_change}%")
                print(f"Headline: {article.get('title')}")
                print(f"Brief: {article.get('description')}")
                print(f"URL: {article.get('url')}\n")
                
        except requests.exceptions.RequestException as e:
            logging.error(f"Network error occurred during pipeline execution: {e}")
        except Exception as e:
            logging.error(f"System failure: {e}")

if __name__ == "__main__":
    # Initialize and run the surveillance bot
    tracker = MarketSurveillance(ticker="TSLA")
    tracker.execute_pipeline()
