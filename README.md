# 📊 Trade Analyzer

Analyze your trading history and learn from your patterns. Upload your exchange CSVs and get instant insights.

![Trade Analyzer](https://img.shields.io/badge/Built%20with-Streamlit-ff4b4b?style=for-the-badge)

## Features

- 📈 **P&L Analysis** — See your profit/loss by asset
- 🎯 **Win Rate** — Understand your success rate and profit factor
- ⏰ **Time Patterns** — Find your best and worst trading hours/days
- 📊 **HODL Comparison** — Would you have been better off just holding?
- 📚 **Personalized Lessons** — Get actionable insights from your data

## Supported Exchanges

- ✅ Kraken
- ✅ Hyperliquid
- 🔜 Coinbase (coming soon)
- 🔜 Binance (coming soon)

## Quick Start

### Run Locally

```bash
# Clone the repo
git clone https://github.com/YOUR_USERNAME/trade-analyzer.git
cd trade-analyzer

# Install dependencies
pip install -r requirements.txt

# Run the app
streamlit run app.py
```

Then open http://localhost:8501 in your browser.

### Deploy to Streamlit Cloud (Free)

1. Fork this repo to your GitHub account
2. Go to [share.streamlit.io](https://share.streamlit.io)
3. Click "New app"
4. Select your forked repo
5. Set the main file path to `app.py`
6. Click "Deploy"

Your app will be live at `https://YOUR_APP_NAME.streamlit.app`

## How to Export Your Trade History

### Kraken

1. Go to [Kraken](https://www.kraken.com)
2. Navigate to **History** → **Export**
3. Select **Trades**
4. Choose your date range
5. Click **Export**

### Hyperliquid

1. Go to [Hyperliquid](https://app.hyperliquid.xyz)
2. Click on your account → **Trade History**
3. Click **Export CSV**

## Privacy

⚠️ **Your data never leaves your browser/server.**

- All analysis is done locally
- No data is sent to external servers (except CoinGecko for current prices)
- No data is stored after your session ends

## Contributing

PRs welcome! Ideas for new features:

- [ ] More exchange parsers (Coinbase, Binance, etc.)
- [ ] On-chain wallet analysis
- [ ] Tax report generation
- [ ] PDF export

## License

MIT

