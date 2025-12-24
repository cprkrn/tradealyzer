"""
CSV Parsers for different exchanges.
"""

import pandas as pd
from datetime import datetime
from typing import Optional
from dataclasses import dataclass


@dataclass
class Trade:
    """Unified trade format."""
    timestamp: datetime
    source: str
    asset: str
    side: str  # 'buy' or 'sell'
    amount: float
    price: float
    value_usd: float
    fee_usd: float
    pnl: Optional[float] = None


def detect_exchange(df: pd.DataFrame) -> str:
    """Detect which exchange the CSV is from."""
    columns = set(df.columns.str.lower())
    
    if 'txid' in columns and 'ordertxid' in columns:
        return 'kraken'
    elif 'closedpnl' in columns or 'closedpnl' in columns:
        return 'hyperliquid'
    elif 'coin' in columns and 'dir' in columns:
        return 'hyperliquid'
    else:
        return 'unknown'


def parse_kraken(df: pd.DataFrame) -> list[Trade]:
    """Parse Kraken trade history CSV."""
    trades = []
    
    for _, row in df.iterrows():
        try:
            # Parse timestamp
            time_str = str(row['time'])
            try:
                timestamp = datetime.strptime(time_str, '%Y-%m-%d %H:%M:%S.%f')
            except:
                timestamp = datetime.strptime(time_str, '%Y-%m-%d %H:%M:%S')
            
            # Parse pair to get base asset
            pair = str(row['pair'])
            if '/' in pair:
                base_asset = pair.split('/')[0]
            else:
                base_asset = pair[:3] if len(pair) == 6 else pair[:4]
            
            # Normalize asset names
            asset_map = {'XBT': 'BTC', 'XXBT': 'BTC', 'XETH': 'ETH', 'XXDG': 'DOGE'}
            base_asset = asset_map.get(base_asset, base_asset)
            
            trade = Trade(
                timestamp=timestamp,
                source='kraken',
                asset=base_asset,
                side=str(row['type']).lower(),
                amount=float(row['vol']),
                price=float(row['price']),
                value_usd=float(row['cost']),
                fee_usd=float(row['fee']),
                pnl=None
            )
            trades.append(trade)
        except Exception as e:
            continue
    
    return trades


def parse_hyperliquid(df: pd.DataFrame) -> list[Trade]:
    """Parse Hyperliquid trade history CSV."""
    trades = []
    
    for _, row in df.iterrows():
        try:
            # Parse timestamp (format: 12/3/2024 - 10:31:30)
            time_str = str(row['time'])
            try:
                timestamp = datetime.strptime(time_str, '%m/%d/%Y - %H:%M:%S')
            except:
                try:
                    timestamp = datetime.strptime(time_str, '%Y-%m-%d %H:%M:%S')
                except:
                    timestamp = datetime.now()
            
            # Parse coin
            coin = str(row['coin'])
            asset = coin.split('/')[0] if '/' in coin else coin
            
            # Parse direction
            side = str(row['dir']).lower()
            
            # Parse P&L
            pnl_val = row.get('closedPnl', row.get('closedpnl', None))
            pnl = float(pnl_val) if pnl_val and str(pnl_val).strip() else None
            
            trade = Trade(
                timestamp=timestamp,
                source='hyperliquid',
                asset=asset,
                side=side,
                amount=float(row['sz']),
                price=float(row['px']),
                value_usd=float(row['ntl']),
                fee_usd=float(row['fee']),
                pnl=pnl
            )
            trades.append(trade)
        except Exception as e:
            continue
    
    return trades


def parse_csv(df: pd.DataFrame) -> tuple[list[Trade], str]:
    """Auto-detect and parse a CSV file."""
    exchange = detect_exchange(df)
    
    if exchange == 'kraken':
        return parse_kraken(df), 'Kraken'
    elif exchange == 'hyperliquid':
        return parse_hyperliquid(df), 'Hyperliquid'
    else:
        return [], 'Unknown'

