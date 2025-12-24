"""
Analysis functions for trade data.
"""

import pandas as pd
import numpy as np
from collections import defaultdict
from datetime import datetime, timedelta
from typing import Optional
import requests


def calculate_pnl_by_asset(trades: list) -> dict:
    """Calculate P&L for each asset using FIFO method."""
    asset_trades = defaultdict(list)
    for trade in trades:
        asset_trades[trade.asset].append(trade)
    
    results = {}
    
    for asset, asset_trade_list in asset_trades.items():
        sorted_trades = sorted(asset_trade_list, key=lambda t: t.timestamp)
        
        buy_lots = []
        realized_pnl = 0
        total_bought = 0
        total_sold = 0
        total_buy_value = 0
        total_sell_value = 0
        total_fees = 0
        
        for trade in sorted_trades:
            total_fees += trade.fee_usd
            
            if trade.side == 'buy':
                buy_lots.append({
                    'amount': trade.amount,
                    'price': trade.price,
                    'value': trade.value_usd,
                    'timestamp': trade.timestamp
                })
                total_bought += trade.amount
                total_buy_value += trade.value_usd
                
            elif trade.side == 'sell':
                total_sold += trade.amount
                total_sell_value += trade.value_usd
                
                sell_remaining = trade.amount
                sell_price = trade.price
                
                while sell_remaining > 0 and buy_lots:
                    lot = buy_lots[0]
                    
                    if lot['amount'] <= sell_remaining:
                        cost_basis = lot['value']
                        sell_value = lot['amount'] * sell_price
                        realized_pnl += sell_value - cost_basis
                        sell_remaining -= lot['amount']
                        buy_lots.pop(0)
                    else:
                        fraction = sell_remaining / lot['amount']
                        cost_basis = lot['value'] * fraction
                        sell_value = sell_remaining * sell_price
                        realized_pnl += sell_value - cost_basis
                        lot['amount'] -= sell_remaining
                        lot['value'] -= cost_basis
                        sell_remaining = 0
        
        remaining_amount = sum(lot['amount'] for lot in buy_lots)
        remaining_cost_basis = sum(lot['value'] for lot in buy_lots)
        
        results[asset] = {
            'total_bought': total_bought,
            'total_sold': total_sold,
            'total_buy_value': total_buy_value,
            'total_sell_value': total_sell_value,
            'realized_pnl': realized_pnl,
            'total_fees': total_fees,
            'net_pnl': realized_pnl - total_fees,
            'remaining_position': remaining_amount,
            'remaining_cost_basis': remaining_cost_basis,
            'num_trades': len(sorted_trades)
        }
    
    return results


def calculate_win_rate(trades: list) -> dict:
    """Calculate win rate from trades with P&L data."""
    trades_with_pnl = [t for t in trades if t.pnl is not None]
    
    if not trades_with_pnl:
        return {'available': False}
    
    wins = [t for t in trades_with_pnl if t.pnl > 0]
    losses = [t for t in trades_with_pnl if t.pnl < 0]
    breakeven = [t for t in trades_with_pnl if t.pnl == 0]
    
    total_pnl = sum(t.pnl for t in trades_with_pnl)
    avg_win = np.mean([t.pnl for t in wins]) if wins else 0
    avg_loss = np.mean([t.pnl for t in losses]) if losses else 0
    
    return {
        'available': True,
        'total_trades': len(trades_with_pnl),
        'wins': len(wins),
        'losses': len(losses),
        'breakeven': len(breakeven),
        'win_rate': len(wins) / len(trades_with_pnl) * 100 if trades_with_pnl else 0,
        'total_pnl': total_pnl,
        'avg_win': avg_win,
        'avg_loss': avg_loss,
        'profit_factor': abs(avg_win / avg_loss) if avg_loss != 0 else float('inf'),
        'best_trade': max(t.pnl for t in trades_with_pnl),
        'worst_trade': min(t.pnl for t in trades_with_pnl),
    }


def analyze_by_time(trades: list) -> dict:
    """Analyze performance by hour and day of week."""
    if not trades:
        return {}
    
    # Filter trades with P&L
    trades_with_pnl = [t for t in trades if t.pnl is not None]
    
    # By hour
    hour_data = defaultdict(lambda: {'pnl': 0, 'trades': 0, 'wins': 0})
    for t in trades_with_pnl:
        hour = t.timestamp.hour
        hour_data[hour]['pnl'] += t.pnl
        hour_data[hour]['trades'] += 1
        if t.pnl > 0:
            hour_data[hour]['wins'] += 1
    
    # By day of week
    day_data = defaultdict(lambda: {'pnl': 0, 'trades': 0, 'wins': 0})
    for t in trades_with_pnl:
        day = t.timestamp.strftime('%A')
        day_data[day]['pnl'] += t.pnl
        day_data[day]['trades'] += 1
        if t.pnl > 0:
            day_data[day]['wins'] += 1
    
    # By month
    month_data = defaultdict(lambda: {'pnl': 0, 'trades': 0, 'wins': 0, 'fees': 0})
    for t in trades:
        month = t.timestamp.strftime('%Y-%m')
        if t.pnl is not None:
            month_data[month]['pnl'] += t.pnl
            if t.pnl > 0:
                month_data[month]['wins'] += 1
        month_data[month]['trades'] += 1
        month_data[month]['fees'] += t.fee_usd
    
    # Find best/worst
    best_hour = max(hour_data.items(), key=lambda x: x[1]['pnl']) if hour_data else (0, {'pnl': 0})
    worst_hour = min(hour_data.items(), key=lambda x: x[1]['pnl']) if hour_data else (0, {'pnl': 0})
    
    best_day = max(day_data.items(), key=lambda x: x[1]['pnl']) if day_data else ('N/A', {'pnl': 0})
    worst_day = min(day_data.items(), key=lambda x: x[1]['pnl']) if day_data else ('N/A', {'pnl': 0})
    
    return {
        'by_hour': dict(hour_data),
        'by_day': dict(day_data),
        'by_month': dict(month_data),
        'best_hour': best_hour,
        'worst_hour': worst_hour,
        'best_day': best_day,
        'worst_day': worst_day,
    }


def get_current_prices() -> dict:
    """Get current prices for common assets."""
    prices = {}
    
    try:
        url = "https://api.coingecko.com/api/v3/simple/price"
        params = {
            "ids": "bitcoin,ethereum,solana,celestia,dymension,hyperliquid,dogecoin",
            "vs_currencies": "usd"
        }
        response = requests.get(url, params=params, timeout=10)
        data = response.json()
        
        mapping = {
            'bitcoin': 'BTC',
            'ethereum': 'ETH',
            'solana': 'SOL',
            'celestia': 'TIA',
            'dymension': 'DYM',
            'hyperliquid': 'HYPE',
            'dogecoin': 'DOGE'
        }
        
        for cg_id, symbol in mapping.items():
            if cg_id in data:
                prices[symbol] = data[cg_id]['usd']
    except:
        pass
    
    return prices


def calculate_hodl_comparison(trades: list) -> dict:
    """Compare trading performance vs buy-and-hold."""
    asset_trades = defaultdict(list)
    for trade in trades:
        asset_trades[trade.asset].append(trade)
    
    comparisons = {}
    current_prices = get_current_prices()
    
    for asset, asset_trade_list in asset_trades.items():
        if asset not in current_prices:
            continue
            
        current_price = current_prices[asset]
        
        total_buy_cost = sum(t.value_usd for t in asset_trade_list if t.side == 'buy')
        total_bought = sum(t.amount for t in asset_trade_list if t.side == 'buy')
        total_sell_revenue = sum(t.value_usd for t in asset_trade_list if t.side == 'sell')
        total_sold = sum(t.amount for t in asset_trade_list if t.side == 'sell')
        
        remaining = total_bought - total_sold
        current_value = remaining * current_price
        
        actual_value = total_sell_revenue + current_value
        actual_pnl = actual_value - total_buy_cost
        
        hodl_value = total_bought * current_price
        hodl_pnl = hodl_value - total_buy_cost
        
        trading_impact = actual_pnl - hodl_pnl
        
        if total_buy_cost > 0:  # Only include assets with buys
            comparisons[asset] = {
                'total_buy_cost': total_buy_cost,
                'total_bought': total_bought,
                'total_sold': total_sold,
                'remaining': remaining,
                'actual_pnl': actual_pnl,
                'hodl_pnl': hodl_pnl,
                'trading_impact': trading_impact,
                'current_price': current_price,
                'verdict': 'Trading helped' if trading_impact > 0 else "Should have HODL'd"
            }
    
    return comparisons


def find_streaks(trades: list) -> dict:
    """Find longest winning and losing streaks."""
    trades_with_pnl = sorted([t for t in trades if t.pnl is not None], key=lambda x: x.timestamp)
    
    if not trades_with_pnl:
        return {'max_win_streak': 0, 'max_loss_streak': 0}
    
    max_win_streak = 0
    max_loss_streak = 0
    current_win = 0
    current_loss = 0
    
    for t in trades_with_pnl:
        if t.pnl > 0:
            current_win += 1
            current_loss = 0
            max_win_streak = max(max_win_streak, current_win)
        elif t.pnl < 0:
            current_loss += 1
            current_win = 0
            max_loss_streak = max(max_loss_streak, current_loss)
        else:
            current_win = 0
            current_loss = 0
    
    return {
        'max_win_streak': max_win_streak,
        'max_loss_streak': max_loss_streak
    }


def generate_lessons(
    trades: list,
    pnl_by_asset: dict,
    win_rate: dict,
    time_analysis: dict,
    hodl_comparison: dict
) -> list[str]:
    """Generate explicit lessons and takeaways."""
    lessons = []
    
    # Overall P&L
    total_realized = sum(r['realized_pnl'] for r in pnl_by_asset.values())
    total_fees = sum(r['total_fees'] for r in pnl_by_asset.values())
    net_pnl = total_realized - total_fees
    
    if net_pnl > 0:
        lessons.append(f"✅ You're profitable! Net realized P&L: ${net_pnl:,.2f}")
    else:
        lessons.append(f"❌ Net realized P&L: ${net_pnl:,.2f}. Trading has cost you money.")
    
    # Fee impact
    if total_fees > 100 and total_realized != 0:
        fee_pct = abs(total_fees / total_realized) * 100
        lessons.append(f"💸 Fees: ${total_fees:,.2f} ({fee_pct:.1f}% of gross P&L). Consider fewer trades.")
    
    # HODL comparison
    if hodl_comparison:
        total_trading_impact = sum(c.get('trading_impact', 0) for c in hodl_comparison.values())
        if total_trading_impact < -100:
            lessons.append(f"📉 Trading cost you ${abs(total_trading_impact):,.2f} vs just holding.")
        elif total_trading_impact > 100:
            lessons.append(f"📈 Trading earned ${total_trading_impact:,.2f} more than just holding!")
    
    # Win rate
    if win_rate.get('available'):
        wr = win_rate['win_rate']
        if wr < 50 and win_rate.get('profit_factor', 0) > 2:
            lessons.append(f"🎯 Win rate: {wr:.1f}% but profit factor: {win_rate['profit_factor']:.1f}x. You cut losses well!")
        elif wr < 40:
            lessons.append(f"🎯 Win rate: {wr:.1f}%. Consider being more selective.")
        else:
            lessons.append(f"🎯 Win rate: {wr:.1f}%. Solid performance.")
        
        if win_rate.get('avg_loss', 0) != 0:
            rr = abs(win_rate['avg_win'] / win_rate['avg_loss'])
            if rr < 1:
                lessons.append(f"⚠️ Avg win < Avg loss. Cut losses faster!")
    
    # Time patterns
    if time_analysis.get('best_day') and time_analysis.get('worst_day'):
        best_day = time_analysis['best_day']
        worst_day = time_analysis['worst_day']
        
        if best_day[1]['trades'] > 10:
            wr = best_day[1]['wins'] / best_day[1]['trades'] * 100
            lessons.append(f"📅 Best day: {best_day[0]} ({wr:.0f}% win rate)")
        
        if worst_day[1]['trades'] > 10:
            wr = worst_day[1]['wins'] / worst_day[1]['trades'] * 100
            lessons.append(f"📅 Worst day: {worst_day[0]} ({wr:.0f}% win rate). Avoid trading this day!")
    
    # Asset-specific
    for asset, data in pnl_by_asset.items():
        if data['net_pnl'] < -500:
            lessons.append(f"🚫 {asset}: -${abs(data['net_pnl']):,.2f}. Consider avoiding.")
        elif data['net_pnl'] > 1000:
            lessons.append(f"⭐ {asset}: +${data['net_pnl']:,.2f}. This is your strength.")
    
    # Streaks
    streaks = find_streaks(trades)
    if streaks['max_loss_streak'] > 20:
        lessons.append(f"💀 Longest losing streak: {streaks['max_loss_streak']} trades. Take breaks!")
    
    # Overtrading
    if len(trades) > 100:
        days_span = (max(t.timestamp for t in trades) - min(t.timestamp for t in trades)).days
        if days_span > 0:
            trades_per_day = len(trades) / days_span
            if trades_per_day > 3:
                lessons.append(f"🔄 {trades_per_day:.1f} trades/day. Consider trading less frequently.")
    
    return lessons

