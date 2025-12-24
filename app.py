"""
Trade Analyzer - Streamlit App
Analyze your trading history from Kraken, Hyperliquid, and other exchanges.
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime

from analyzers import (
    parse_csv,
    calculate_pnl_by_asset,
    calculate_win_rate,
    analyze_by_time,
    calculate_hodl_comparison,
    generate_lessons
)

# Page config
st.set_page_config(
    page_title="Trade Analyzer",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .metric-card {
        background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
        border-radius: 12px;
        padding: 20px;
        margin: 10px 0;
    }
    .positive { color: #00d4aa; }
    .negative { color: #ff6b6b; }
    .stMetric > div {
        background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
        border-radius: 12px;
        padding: 15px;
    }
</style>
""", unsafe_allow_html=True)


def main():
    st.title("📊 Trade Analyzer")
    st.markdown("*Analyze your trading history and learn from your patterns*")
    
    # Sidebar
    with st.sidebar:
        st.header("📁 Upload Data")
        st.markdown("Upload your trade history CSVs")
        
        uploaded_files = st.file_uploader(
            "Drop your CSVs here",
            type=['csv'],
            accept_multiple_files=True,
            help="Supports Kraken and Hyperliquid exports"
        )
        
        st.markdown("---")
        st.markdown("### Supported Exchanges")
        st.markdown("✅ Kraken")
        st.markdown("✅ Hyperliquid")
        st.markdown("🔜 Coinbase (coming soon)")
        st.markdown("🔜 Binance (coming soon)")
    
    if not uploaded_files:
        # Welcome screen
        st.markdown("---")
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("### 🚀 Get Started")
            st.markdown("""
            1. **Export your trade history** from your exchange
            2. **Upload the CSV file(s)** using the sidebar
            3. **Get instant insights** on your trading performance
            """)
        
        with col2:
            st.markdown("### 📈 What You'll Learn")
            st.markdown("""
            - P&L breakdown by asset
            - Win rate and profit factor
            - Best/worst trading times
            - HODL comparison
            - Personalized lessons
            """)
        
        st.markdown("---")
        st.info("👈 Upload your trade history CSV to get started!")
        return
    
    # Parse all uploaded files
    all_trades = []
    sources = []
    
    with st.spinner("Parsing trade data..."):
        for file in uploaded_files:
            try:
                df = pd.read_csv(file)
                trades, exchange = parse_csv(df)
                all_trades.extend(trades)
                sources.append(f"{exchange} ({len(trades)} trades)")
            except Exception as e:
                st.error(f"Error parsing {file.name}: {e}")
    
    if not all_trades:
        st.error("No trades found in the uploaded files. Please check the format.")
        return
    
    # Display sources
    st.success(f"✅ Loaded {len(all_trades)} trades from: {', '.join(sources)}")
    
    # Date range
    min_date = min(t.timestamp for t in all_trades)
    max_date = max(t.timestamp for t in all_trades)
    st.caption(f"📅 Date range: {min_date.strftime('%Y-%m-%d')} to {max_date.strftime('%Y-%m-%d')}")
    
    st.markdown("---")
    
    # Run analysis
    with st.spinner("Analyzing..."):
        pnl_by_asset = calculate_pnl_by_asset(all_trades)
        win_rate = calculate_win_rate(all_trades)
        time_analysis = analyze_by_time(all_trades)
        hodl_comparison = calculate_hodl_comparison(all_trades)
        lessons = generate_lessons(all_trades, pnl_by_asset, win_rate, time_analysis, hodl_comparison)
    
    # =========================================================================
    # SUMMARY METRICS
    # =========================================================================
    st.header("📊 Summary")
    
    total_pnl = sum(r['net_pnl'] for r in pnl_by_asset.values())
    total_fees = sum(r['total_fees'] for r in pnl_by_asset.values())
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric(
            "Net P&L",
            f"${total_pnl:,.2f}",
            delta=f"{'Profitable' if total_pnl > 0 else 'Loss'}"
        )
    
    with col2:
        if win_rate.get('available'):
            st.metric(
                "Win Rate",
                f"{win_rate['win_rate']:.1f}%",
                delta=f"{win_rate['wins']}/{win_rate['total_trades']} trades"
            )
        else:
            st.metric("Total Trades", f"{len(all_trades)}")
    
    with col3:
        if win_rate.get('available') and win_rate.get('profit_factor'):
            pf = win_rate['profit_factor']
            st.metric(
                "Profit Factor",
                f"{pf:.2f}x" if pf < 100 else "∞",
                delta="Good" if pf > 1.5 else "Needs work"
            )
        else:
            st.metric("Total Fees", f"${total_fees:,.2f}")
    
    with col4:
        st.metric("Total Fees", f"${total_fees:,.2f}")
    
    # =========================================================================
    # P&L BY ASSET
    # =========================================================================
    st.markdown("---")
    st.header("💰 P&L by Asset")
    
    # Create DataFrame for display
    asset_data = []
    for asset, data in sorted(pnl_by_asset.items(), key=lambda x: x[1]['net_pnl'], reverse=True):
        asset_data.append({
            'Asset': asset,
            'Trades': data['num_trades'],
            'Bought': f"${data['total_buy_value']:,.0f}",
            'Sold': f"${data['total_sell_value']:,.0f}",
            'Net P&L': data['net_pnl'],
            'Fees': f"${data['total_fees']:,.2f}"
        })
    
    df_assets = pd.DataFrame(asset_data)
    
    # Color the P&L column
    def color_pnl(val):
        color = '#00d4aa' if val > 0 else '#ff6b6b'
        return f'color: {color}; font-weight: bold'
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.dataframe(
            df_assets.style.applymap(color_pnl, subset=['Net P&L']).format({'Net P&L': '${:,.2f}'}),
            use_container_width=True,
            hide_index=True
        )
    
    with col2:
        # Pie chart
        pnl_values = [max(0, d['net_pnl']) for d in pnl_by_asset.values()]
        if sum(pnl_values) > 0:
            fig = px.pie(
                names=list(pnl_by_asset.keys()),
                values=[max(0, d['net_pnl']) for d in pnl_by_asset.values()],
                title="Profit Distribution",
                hole=0.4
            )
            fig.update_layout(
                paper_bgcolor='rgba(0,0,0,0)',
                plot_bgcolor='rgba(0,0,0,0)',
                font_color='white'
            )
            st.plotly_chart(fig, use_container_width=True)
    
    # =========================================================================
    # WIN RATE ANALYSIS
    # =========================================================================
    if win_rate.get('available'):
        st.markdown("---")
        st.header("🎯 Win Rate Analysis")
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Wins", win_rate['wins'])
        with col2:
            st.metric("Losses", win_rate['losses'])
        with col3:
            st.metric("Avg Win", f"${win_rate['avg_win']:,.2f}")
        with col4:
            st.metric("Avg Loss", f"${win_rate['avg_loss']:,.2f}")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.metric("Best Trade", f"${win_rate['best_trade']:,.2f}")
        with col2:
            st.metric("Worst Trade", f"${win_rate['worst_trade']:,.2f}")
    
    # =========================================================================
    # TIME ANALYSIS
    # =========================================================================
    if time_analysis.get('by_hour') or time_analysis.get('by_day'):
        st.markdown("---")
        st.header("⏰ Performance by Time")
        
        col1, col2 = st.columns(2)
        
        with col1:
            if time_analysis.get('by_day'):
                # Day of week chart
                days_order = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
                day_pnl = []
                day_wr = []
                
                for day in days_order:
                    if day in time_analysis['by_day']:
                        d = time_analysis['by_day'][day]
                        day_pnl.append(d['pnl'])
                        wr = (d['wins'] / d['trades'] * 100) if d['trades'] > 0 else 0
                        day_wr.append(wr)
                    else:
                        day_pnl.append(0)
                        day_wr.append(0)
                
                fig = go.Figure()
                fig.add_trace(go.Bar(
                    x=days_order,
                    y=day_pnl,
                    name='P&L',
                    marker_color=['#00d4aa' if p > 0 else '#ff6b6b' for p in day_pnl]
                ))
                fig.update_layout(
                    title="P&L by Day of Week",
                    paper_bgcolor='rgba(0,0,0,0)',
                    plot_bgcolor='rgba(0,0,0,0)',
                    font_color='white'
                )
                st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            if time_analysis.get('by_hour'):
                # Hour chart
                hours = list(range(24))
                hour_pnl = [time_analysis['by_hour'].get(h, {'pnl': 0})['pnl'] for h in hours]
                
                fig = go.Figure()
                fig.add_trace(go.Bar(
                    x=[f"{h}:00" for h in hours],
                    y=hour_pnl,
                    name='P&L',
                    marker_color=['#00d4aa' if p > 0 else '#ff6b6b' for p in hour_pnl]
                ))
                fig.update_layout(
                    title="P&L by Hour",
                    paper_bgcolor='rgba(0,0,0,0)',
                    plot_bgcolor='rgba(0,0,0,0)',
                    font_color='white'
                )
                st.plotly_chart(fig, use_container_width=True)
        
        # Best/worst times
        col1, col2 = st.columns(2)
        
        with col1:
            if time_analysis.get('best_day'):
                best = time_analysis['best_day']
                st.success(f"🏆 **Best Day:** {best[0]} (${best[1]['pnl']:,.2f})")
            if time_analysis.get('best_hour'):
                best = time_analysis['best_hour']
                st.success(f"🏆 **Best Hour:** {best[0]}:00 (${best[1]['pnl']:,.2f})")
        
        with col2:
            if time_analysis.get('worst_day'):
                worst = time_analysis['worst_day']
                st.error(f"💀 **Worst Day:** {worst[0]} (${worst[1]['pnl']:,.2f})")
            if time_analysis.get('worst_hour'):
                worst = time_analysis['worst_hour']
                st.error(f"💀 **Worst Hour:** {worst[0]}:00 (${worst[1]['pnl']:,.2f})")
    
    # =========================================================================
    # HODL COMPARISON
    # =========================================================================
    if hodl_comparison:
        st.markdown("---")
        st.header("📈 HODL Comparison")
        st.caption("What if you had just held instead of trading?")
        
        hodl_data = []
        for asset, data in sorted(hodl_comparison.items(), key=lambda x: x[1]['trading_impact'], reverse=True):
            hodl_data.append({
                'Asset': asset,
                'Your P&L': data['actual_pnl'],
                'HODL P&L': data['hodl_pnl'],
                'Trading Impact': data['trading_impact'],
                'Verdict': data['verdict']
            })
        
        df_hodl = pd.DataFrame(hodl_data)
        
        st.dataframe(
            df_hodl.style.applymap(
                lambda x: 'color: #00d4aa' if isinstance(x, (int, float)) and x > 0 else 'color: #ff6b6b' if isinstance(x, (int, float)) and x < 0 else '',
                subset=['Your P&L', 'HODL P&L', 'Trading Impact']
            ).format({
                'Your P&L': '${:,.0f}',
                'HODL P&L': '${:,.0f}',
                'Trading Impact': '${:+,.0f}'
            }),
            use_container_width=True,
            hide_index=True
        )
        
        total_impact = sum(d['trading_impact'] for d in hodl_comparison.values())
        if total_impact > 0:
            st.success(f"✅ **Trading helped!** You made ${total_impact:,.2f} more than just holding.")
        else:
            st.error(f"❌ **Should have HODL'd.** You lost ${abs(total_impact):,.2f} by trading.")
    
    # =========================================================================
    # LESSONS
    # =========================================================================
    st.markdown("---")
    st.header("📚 Lessons Learned")
    
    for lesson in lessons:
        if lesson.startswith("✅") or lesson.startswith("📈") or lesson.startswith("⭐"):
            st.success(lesson)
        elif lesson.startswith("❌") or lesson.startswith("💀") or lesson.startswith("🚫") or lesson.startswith("⚠️"):
            st.error(lesson)
        else:
            st.info(lesson)
    
    # =========================================================================
    # MONTHLY BREAKDOWN
    # =========================================================================
    if time_analysis.get('by_month'):
        st.markdown("---")
        st.header("📅 Monthly Performance")
        
        months = sorted(time_analysis['by_month'].keys())
        month_pnl = [time_analysis['by_month'][m]['pnl'] for m in months]
        month_trades = [time_analysis['by_month'][m]['trades'] for m in months]
        
        fig = go.Figure()
        fig.add_trace(go.Bar(
            x=months,
            y=month_pnl,
            name='Net P&L',
            marker_color=['#00d4aa' if p > 0 else '#ff6b6b' for p in month_pnl]
        ))
        fig.update_layout(
            title="Monthly P&L",
            xaxis_title="Month",
            yaxis_title="P&L ($)",
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            font_color='white'
        )
        st.plotly_chart(fig, use_container_width=True)
    
    # Footer
    st.markdown("---")
    st.caption("Built with ❤️ for traders who want to learn from their data")


if __name__ == "__main__":
    main()

