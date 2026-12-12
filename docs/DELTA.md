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

Minimum lot sizes and the round-trip fee per product are tabulated in
`docs/DELTA_LOTS_AND_FEES.md`. One lot is one contract, the minimum order is one
contract, and commission is charged per side plus 18% GST, so a round trip costs
roughly twice the advertised taker rate. Regenerate that page from `/v2/products`
and `/v2/tickers` when the catalogue changes.

The worker treats network timeouts after an order submission as `unknown` and
stops for reconciliation. Reconciliation uses Delta's client order ID endpoint.
The configured Delta account is treated as a real production account. Keep live
execution disabled until account identity, product metadata, contract sizing, and
close behavior have been checked. A demo account is supported only when the
operator explicitly changes `DELTA_API_URL` to the documented India testnet host
and supplies matching testnet credentials.
