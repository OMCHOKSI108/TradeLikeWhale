# Delta Exchange integration

The worker can use Delta Exchange as its live market-data provider and execution
venue. The integration targets the Delta India REST API by default:
`https://api.india.delta.exchange`.

## Configuration

```dotenv
TRADING_MODE=live
TRADING_PROVIDER=delta
TRADING_ENABLED=false
ALLOW_LIVE_TRADING=false
DELTA_API_URL=https://api.india.delta.exchange
DELTA_API_KEY=...
DELTA_API_SECRET=...
DELTA_ACCOUNT_ID=...
```

Delta requires HMAC-SHA256 signatures over `METHOD + timestamp + path + query +
body`; the timestamp must be fresh within five seconds. The adapter signs every
private request and never retries an order mutation automatically.

Market data uses public products, tickers, and historical candles. Orders use
the product ID resolved from the product symbol and attach the strategy stop and
target as Delta bracket prices. Delta order size is an integer number of
contracts, unlike MT5 lots. Set the application lot size to a valid contract
count for the selected product.

The worker treats network timeouts after an order submission as `unknown` and
stops for reconciliation. Reconciliation uses Delta's client order ID endpoint.
Use a Delta demo/testnet API URL and key for initial verification; do not enable
live execution until account identity, product metadata, contract sizing, and
close behavior have been checked.
