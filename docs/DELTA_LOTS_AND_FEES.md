# Delta Exchange: lot sizes and round-trip fees

Reference for the minimum tradable size and the fee cost per lot on Delta
Exchange India. "Minimum quantity" is not a number you can guess: Delta
sizes orders in **integer contracts**, and one contract is a different amount
of money for every product.

## Provenance

| | |
| --- | --- |
| Source | `GET /v2/products` and `GET /v2/tickers` |
| Snapshot taken | Sat, 12 Dec 2026 15:53:47 GMT |
| Live products | 1371 (252 perpetuals, 4 spot, 1115 options) |
| `min_order_size` in product specs | not set on any perpetual |

Prices move; every fee column is priced at the snapshot mark price. Re-run
the snippet at the end to refresh. Nothing here places an order.

## The lot we actually traded

The execution test on this account was **1 lot**, which on Delta means:

| | |
| --- | --- |
| Product | `BTCUSD` perpetual |
| 1 lot | 1 contract = **0.001 BTC** (`contract_value`) |
| Fill price | $48,088.50 |
| Notional | $48.09 |
| Entry fee | $0.02837222 |
| Exit fee | $0.02837192 |
| **Round-trip fee** | **$0.05674414** |
| Gross price P&L | −$0.0005 (48,088.50 → 48,088.00) |
| **Net** | **−$0.05724414** |

So one "minimum lot" is not one unit of the asset. It is one contract, and
the contract size is a per-product constant you must read from
`contract_value`.

## How Delta counts lots

1. **1 lot = 1 contract.** There is no fractional quantity. `OrderIntent.volume`
   becomes an integer contract count and the adapter rejects anything below 1.
2. **Minimum order = 1 contract.** No perpetual reports a minimum contract count;
   `min_order_size` is absent from every product spec, so 1 is the minimum and
   the step.
3. **Notional = `contract_value` × mark price.** `contract_value` is the size of
   one contract in the underlying's own unit (0.001 BTC, 0.01 ETH, 0.1 SILVER,
   0.01 COINB stock, …). Multiply by price for the USD you actually control.
4. **Margin = notional × `initial_margin`%.** That, not the notional, is what the
   order consumes from the wallet.

Across all 252 perpetuals one lot ranges from **$0.0061 to $88.71** notional
(median **$1.11**). Minimum lot alone tells you nothing about risk.

## How the fee is computed

Delta quotes commission as a **rate per side**, charged in USD:

```
fee_one_side = rate x notional x 1.18
round_trip   = 2 x rate x notional x 1.18
```

The `1.18` is **18% GST**. It is not in the rate the API returns: `BTCUSD`
reports `taker_commission_rate = 0.0005` (0.05%), but the fee actually booked
was `0.02837222 / 48.0885 = 0.059%` per side, and `0.05% x 1.18 = 0.059%`
matches to four decimals. Treat every advertised rate as pre-tax.

Effective round-trip cost as a share of notional:

| Taker rate per side | Round trip incl. GST | Products |
| ---: | ---: | ---: |
| 0.05% | **0.1180%** | 200 |
| 0.02% | **0.0472%** | 48 |
| 0.01% | **0.0236%** | 4 |

A minimum-lot trade must clear that percentage before it earns anything. For
`BTCUSD` that is roughly a $57 favourable move on a 1-contract round trip.
Funding is separate and not included.

## Crypto perpetuals (taker 0.05%, 200 products)

`Min lot` is 1 contract on every row. `Notional` and `Margin` are USD.
`Fee` is both sides including GST, at the snapshot mark price.

| Symbol | Unit | Contract value | Min lot | Notional / lot | Round-trip fee | Fee % | Margin / lot |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `1000BONKUSD` | 1000BONK | 1000 | 1 | 1.897 | 0.002238 | 0.118% | 0.0948 |
| `1000FLOKIUSD` | 1000FLOKI | 100 | 1 | 1.423 | 0.001679 | 0.118% | 0.0712 |
| `1000PEPEUSD` | 1000PEPE | 1000 | 1 | 3.628 | 0.004281 | 0.118% | 0.1814 |
| `1000SATSUSD` | 1000SATS | 1000 | 1 | 0.006200 | 0.000007 | 0.118% | 0.000310 |
| `1000SHIBUSD` | 1000SHIB | 1000 | 1 | 3.248 | 0.003833 | 0.118% | 0.1624 |
| `1MBABYDOGEUSD` | 1MBABYDOGE | 100 | 1 | 0.0210 | 0.000025 | 0.118% | 0.001048 |
| `AAVEUSD` | AAVE | 1 | 1 | 88.71 | 0.1047 | 0.118% | 1.774 |
| `ACTUSD` | ACT | 10 | 1 | 0.1280 | 0.000151 | 0.118% | 0.006400 |
| `ADAUSD` | ADA | 1 | 1 | 0.1260 | 0.000149 | 0.118% | 0.001260 |
| `AIGENSYNUSD` | AIGENSYN | 100 | 1 | 1.068 | 0.001261 | 0.118% | 0.0534 |
| `AINUSD` | AIN | 100 | 1 | 6.431 | 0.007589 | 0.118% | 0.3216 |
| `AIOTUSD` | AIOT | 100 | 1 | 8.189 | 0.009663 | 0.118% | 0.4094 |
| `AIOUSD` | AIO | 100 | 1 | 2.322 | 0.002740 | 0.118% | 0.1161 |
| `AIXBTUSD` | AIXBT | 10 | 1 | 0.0998 | 0.000118 | 0.118% | 0.004988 |
| `AKEUSD` | AKE | 10000 | 1 | 5.456 | 0.006438 | 0.118% | 0.2728 |
| `ALLOUSD` | ALLO | 100 | 1 | 13.52 | 0.0160 | 0.118% | 0.6761 |
| `ALTUSD` | ALT | 10 | 1 | 0.0368 | 0.000043 | 0.118% | 0.001839 |
| `API3USD` | API3 | 10 | 1 | 1.497 | 0.001766 | 0.118% | 0.0748 |
| `APTUSD` | APT | 1 | 1 | 0.3389 | 0.000400 | 0.118% | 0.0169 |
| `ARBUSD` | ARB | 1 | 1 | 0.0987 | 0.000116 | 0.118% | 0.004936 |
| `ARCUSD` | ARC | 10 | 1 | 0.2624 | 0.000310 | 0.118% | 0.0131 |
| `ARIAUSD` | ARIA | 10 | 1 | 2.066 | 0.002438 | 0.118% | 0.1033 |
| `ARKUSD` | ARK | 10 | 1 | 1.101 | 0.001299 | 0.118% | 0.1101 |
| `ARUSD` | AR | 1 | 1 | 1.923 | 0.002269 | 0.118% | 0.0961 |
| `ASTERUSD` | ASTER | 10 | 1 | 3.952 | 0.004663 | 0.118% | 0.1976 |
| `AUCTIONUSD` | AUCTION | 0.1 | 1 | 0.2047 | 0.000242 | 0.118% | 0.0102 |
| `AVAAIUSD` | AVAAI | 100 | 1 | 0.7012 | 0.000827 | 0.118% | 0.0351 |
| `AVAXUSD` | AVAX | 1 | 1 | 5.805 | 0.006850 | 0.118% | 0.0581 |
| `AXSUSD` | AXS | 10 | 1 | 5.095 | 0.006012 | 0.118% | 0.2547 |
| `BANKUSD` | BANK | 100 | 1 | 1.056 | 0.001246 | 0.118% | 0.0528 |
| `BASEDUSD` | BASED | 100 | 1 | 3.952 | 0.004663 | 0.118% | 0.1976 |
| `BBUSD` | BB | 10 | 1 | 0.0403 | 0.000048 | 0.118% | 0.002015 |
| `BCHUSD` | BCH | 0.01 | 1 | 1.866 | 0.002201 | 0.118% | 0.0187 |
| `BEATUSD` | BEAT | 10 | 1 | 0.4359 | 0.000514 | 0.118% | 0.0218 |
| `BERAUSD` | BERA | 1 | 1 | 0.0667 | 0.000079 | 0.118% | 0.003335 |
| `BILLUSD` | BILL | 100 | 1 | 0.3832 | 0.000452 | 0.118% | 0.0192 |
| `BIOUSD` | BIO | 10 | 1 | 0.1239 | 0.000146 | 0.118% | 0.006196 |
| `BLESSUSD` | BLESS | 100 | 1 | 1.283 | 0.001514 | 0.118% | 0.0641 |
| `BLURUSD` | BLUR | 10 | 1 | 0.0340 | 0.000040 | 0.118% | 0.001698 |
| `BMTUSD` | BMT | 10 | 1 | 0.1331 | 0.000157 | 0.118% | 0.006657 |
| `BNBUSD` | BNB | 0.1 | 1 | 45.30 | 0.0535 | 0.118% | 0.4530 |
| `BRUSD` | BR | 10 | 1 | 2.708 | 0.003195 | 0.118% | 0.2708 |
| `BTCUSD` | BTC | 0.001 | 1 | 48.12 | 0.0568 | 0.118% | 0.2406 |
| `BTWUSD` | BTW | 10 | 1 | 42.97 | 0.0507 | 0.118% | 4.297 |
| `BUSD` | B | 100 | 1 | 8.133 | 0.009597 | 0.118% | 0.4066 |
| `CAKEUSD` | CAKE | 1 | 1 | 1.370 | 0.001616 | 0.118% | 0.0685 |
| `CAPUSD` | CAP | 100 | 1 | 12.78 | 0.0151 | 0.118% | 1.278 |
| `CHIPUSD` | CHIP | 100 | 1 | 1.910 | 0.002254 | 0.118% | 0.0955 |
| `COAIUSD` | COAI | 10 | 1 | 1.860 | 0.002195 | 0.118% | 0.0930 |
| `COOKIEUSD` | COOKIE | 10 | 1 | 0.0596 | 0.000070 | 0.118% | 0.002981 |
| `CROSSUSD` | CROSS | 10 | 1 | 1.038 | 0.001225 | 0.118% | 0.0519 |
| `DASHUSD` | DASH | 0.1 | 1 | 2.847 | 0.003359 | 0.118% | 0.1423 |
| `DEEPUSD` | DEEP | 10 | 1 | 0.0951 | 0.000112 | 0.118% | 0.004754 |
| `DOGEUSD` | DOGE | 100 | 1 | 4.806 | 0.005671 | 0.118% | 0.0481 |
| `DOGSUSD` | DOGS | 1000 | 1 | 0.0209 | 0.000025 | 0.118% | 0.001045 |
| `DOODUSD` | DOOD | 10000 | 1 | 11.04 | 0.0130 | 0.118% | 1.104 |
| `DOTUSD` | DOT | 1 | 1 | 0.5453 | 0.000643 | 0.118% | 0.005453 |
| `DUSKUSD` | DUSK | 100 | 1 | 5.317 | 0.006274 | 0.118% | 0.2659 |
| `DYDXUSD` | DYDX | 1 | 1 | 0.0537 | 0.000063 | 0.118% | 0.002683 |
| `EDENUSD` | EDEN | 10 | 1 | 0.9432 | 0.001113 | 0.118% | 0.0472 |
| `EIGENUSD` | EIGEN | 1 | 1 | 0.0654 | 0.000077 | 0.118% | 0.003272 |
| `ENAUSD` | ENA | 1 | 1 | 0.0993 | 0.000117 | 0.118% | 0.004963 |
| `ENJUSD` | ENJ | 100 | 1 | 1.600 | 0.001888 | 0.118% | 0.0800 |
| `ESPORTSUSD` | ESPORTS | 100 | 1 | 0.7804 | 0.000921 | 0.118% | 0.0390 |
| `ETCUSD` | ETC | 0.1 | 1 | 0.4628 | 0.000546 | 0.118% | 0.009256 |
| `ETHFIUSD` | ETHFI | 1 | 1 | 0.3441 | 0.000406 | 0.118% | 0.0172 |
| `ETHUSD` | ETH | 0.01 | 1 | 14.74 | 0.0174 | 0.118% | 0.0737 |
| `EVAAUSD` | EVAA | 1 | 1 | 0.6846 | 0.000808 | 0.118% | 0.0342 |
| `FARTCOINUSD` | FARTCOIN | 1 | 1 | 0.0547 | 0.000065 | 0.118% | 0.002737 |
| `FFUSD` | FF | 100 | 1 | 4.304 | 0.005079 | 0.118% | 0.2152 |
| `FILUSD` | FIL | 1 | 1 | 0.3951 | 0.000466 | 0.118% | 0.007902 |
| `FRAXUSD` | FRAX | 10 | 1 | 1.641 | 0.001936 | 0.118% | 0.0820 |
| `GALAUSD` | GALA | 100 | 1 | 0.1126 | 0.000133 | 0.118% | 0.005630 |
| `GIGGLEUSD` | GIGGLE | 0.1 | 1 | 1.999 | 0.002358 | 0.118% | 0.0999 |
| `GLMUSD` | GLM | 10 | 1 | 0.7792 | 0.000920 | 0.118% | 0.0390 |
| `GOATUSD` | GOAT | 10 | 1 | 0.0980 | 0.000116 | 0.118% | 0.004900 |
| `GRAMUSD` | GRAM | 10 | 1 | 7.706 | 0.009093 | 0.118% | 0.3853 |
| `GRIFFAINUSD` | GRIFFAIN | 10 | 1 | 0.0853 | 0.000101 | 0.118% | 0.004266 |
| `GTCUSD` | GTC | 100 | 1 | 9.392 | 0.0111 | 0.118% | 0.9392 |
| `HANAUSD` | HANA | 100 | 1 | 1.463 | 0.001726 | 0.118% | 0.0731 |
| `HBARUSD` | HBAR | 1 | 1 | 0.0471 | 0.000056 | 0.118% | 0.002356 |
| `HIVEUSD` | HIVE | 10 | 1 | 0.2829 | 0.000334 | 0.118% | 0.0141 |
| `HUSD` | H | 100 | 1 | 0.4495 | 0.000530 | 0.118% | 0.0225 |
| `HYPEUSD` | HYPE | 0.1 | 1 | 6.026 | 0.007111 | 0.118% | 0.3013 |
| `INITUSD` | INIT | 10 | 1 | 1.465 | 0.001729 | 0.118% | 0.0732 |
| `INJUSD` | INJ | 1 | 1 | 4.888 | 0.005768 | 0.118% | 0.2444 |
| `INUSD` | IN | 100 | 1 | 1.645 | 0.001941 | 0.118% | 0.0822 |
| `IOSTUSD` | IOST | 10000 | 1 | 5.064 | 0.005975 | 0.118% | 0.5064 |
| `IOTAUSD` | IOTA | 1 | 1 | 0.0248 | 0.000029 | 0.118% | 0.001242 |
| `IOUSD` | IO | 1 | 1 | 0.0716 | 0.000085 | 0.118% | 0.003581 |
| `IRYSUSD` | IRYS | 100 | 1 | 1.179 | 0.001391 | 0.118% | 0.1179 |
| `JASMYUSD` | JASMY | 100 | 1 | 0.2737 | 0.000323 | 0.118% | 0.0137 |
| `JCTUSD` | JCT | 1000 | 1 | 0.8942 | 0.001055 | 0.118% | 0.0894 |
| `JTOUSD` | JTO | 1 | 1 | 0.1532 | 0.000181 | 0.118% | 0.007659 |
| `JUPUSD` | JUP | 10 | 1 | 1.939 | 0.002288 | 0.118% | 0.0969 |
| `KAITOUSD` | KAITO | 1 | 1 | 0.1129 | 0.000133 | 0.118% | 0.005647 |
| `KITEUSD` | KITE | 100 | 1 | 7.621 | 0.008993 | 0.118% | 0.3810 |
| `KSMUSD` | KSM | 0.1 | 1 | 0.2040 | 0.000241 | 0.118% | 0.0102 |
| `LABUSD` | LAB | 10 | 1 | 0.2425 | 0.000286 | 0.118% | 0.0121 |
| `LAYERUSD` | LAYER | 10 | 1 | 0.3426 | 0.000404 | 0.118% | 0.0171 |
| `LDOUSD` | LDO | 1 | 1 | 0.1881 | 0.000222 | 0.118% | 0.009403 |
| `LIGHTUSD` | LIGHT | 10 | 1 | 2.246 | 0.002651 | 0.118% | 0.1123 |
| `LINKUSD` | LINK | 1 | 1 | 7.248 | 0.008553 | 0.118% | 0.0725 |
| `LISTAUSD` | LISTA | 10 | 1 | 0.7937 | 0.000937 | 0.118% | 0.0397 |
| `LITUSD` | LIT | 10 | 1 | 19.77 | 0.0233 | 0.118% | 0.9887 |
| `LTCUSD` | LTC | 0.1 | 1 | 3.950 | 0.004661 | 0.118% | 0.0395 |
| `MANAUSD` | MANA | 1 | 1 | 0.0501 | 0.000059 | 0.118% | 0.002504 |
| `MANTAUSD` | MANTA | 1 | 1 | 0.0301 | 0.000036 | 0.118% | 0.001505 |
| `MASKUSD` | MASK | 1 | 1 | 0.2252 | 0.000266 | 0.118% | 0.0113 |
| `MELANIAUSD` | MELANIA | 1 | 1 | 0.0436 | 0.000051 | 0.118% | 0.002180 |
| `MEMEUSD` | MEME | 100 | 1 | 0.0349 | 0.000041 | 0.118% | 0.001747 |
| `MEUSD` | ME | 10 | 1 | 0.2762 | 0.000326 | 0.118% | 0.0138 |
| `MMTUSD` | MMT | 10 | 1 | 1.110 | 0.001310 | 0.118% | 0.0555 |
| `MONUSD` | MON | 100 | 1 | 0.6255 | 0.000738 | 0.118% | 0.0313 |
| `MOODENGUSD` | MOODENG | 10 | 1 | 0.2526 | 0.000298 | 0.118% | 0.0126 |
| `MOVEUSD` | MOVE | 10 | 1 | 0.0359 | 0.000042 | 0.118% | 0.001794 |
| `MOVRUSD` | MOVR | 10 | 1 | 3.486 | 0.004113 | 0.118% | 0.3486 |
| `MUBARAKUSD` | MUBARAK | 10 | 1 | 0.2593 | 0.000306 | 0.118% | 0.0130 |
| `MUSD` | M | 10 | 1 | 5.485 | 0.006473 | 0.118% | 0.2743 |
| `NEARUSD` | NEAR | 1 | 1 | 2.534 | 0.002991 | 0.118% | 0.1267 |
| `NEIROUSD` | NEIRO | 1000 | 1 | 0.0381 | 0.000045 | 0.118% | 0.001907 |
| `NMRUSD` | NMR | 1 | 1 | 8.080 | 0.009534 | 0.118% | 0.4040 |
| `NOTUSD` | NOT | 100 | 1 | 0.0237 | 0.000028 | 0.118% | 0.001187 |
| `ONDOUSD` | ONDO | 10 | 1 | 2.175 | 0.002567 | 0.118% | 0.1088 |
| `OPNUSD` | OPN | 100 | 1 | 2.702 | 0.003188 | 0.118% | 0.1351 |
| `OPUSD` | OP | 0.1 | 1 | 0.006103 | 0.000007 | 0.118% | 0.000305 |
| `ORDERUSD` | ORDER | 10 | 1 | 0.2219 | 0.000262 | 0.118% | 0.0111 |
| `ORDIUSD` | ORDI | 0.1 | 1 | 0.2100 | 0.000248 | 0.118% | 0.0105 |
| `PARTIUSD` | PARTI | 100 | 1 | 2.951 | 0.003482 | 0.118% | 0.1476 |
| `PENDLEUSD` | PENDLE | 1 | 1 | 0.9341 | 0.001102 | 0.118% | 0.0467 |
| `PENGUUSD` | PENGU | 100 | 1 | 0.3217 | 0.000380 | 0.118% | 0.0161 |
| `PEOPLEUSD` | PEOPLE | 100 | 1 | 0.4107 | 0.000485 | 0.118% | 0.0205 |
| `PIEVERSEUSD` | PIEVERSE | 10 | 1 | 42.95 | 0.0507 | 0.118% | 2.148 |
| `PIPPINUSD` | PIPPIN | 100 | 1 | 0.9700 | 0.001145 | 0.118% | 0.0485 |
| `PIUSD` | PI | 10 | 1 | 0.5361 | 0.000633 | 0.118% | 0.0268 |
| `PNUTUSD` | PNUT | 1 | 1 | 0.0226 | 0.000027 | 0.118% | 0.001132 |
| `POLUSD` | POL | 10 | 1 | 0.6242 | 0.000737 | 0.118% | 0.0125 |
| `POPCATUSD` | POPCAT | 1 | 1 | 0.0245 | 0.000029 | 0.118% | 0.001227 |
| `PROVEUSD` | PROVE | 10 | 1 | 0.9298 | 0.001097 | 0.118% | 0.0465 |
| `PUMPUSD` | PUMP | 1000 | 1 | 2.340 | 0.002761 | 0.118% | 0.1170 |
| `QNTUSD` | QNT | 0.1 | 1 | 11.39 | 0.0134 | 0.118% | 0.5697 |
| `RAREUSD` | RARE | 100 | 1 | 0.9481 | 0.001119 | 0.118% | 0.0474 |
| `RAVEUSD` | RAVE | 1 | 1 | 0.0651 | 0.000077 | 0.118% | 0.003255 |
| `REDUSD` | RED | 10 | 1 | 0.7459 | 0.000880 | 0.118% | 0.0373 |
| `RIVERUSD` | RIVER | 1 | 1 | 1.088 | 0.001284 | 0.118% | 0.0544 |
| `RLCUSD` | RLC | 10 | 1 | 3.008 | 0.003550 | 0.118% | 0.3008 |
| `RSRUSD` | RSR | 100 | 1 | 0.1037 | 0.000122 | 0.118% | 0.005184 |
| `RUNEUSD` | RUNE | 1 | 1 | 0.4410 | 0.000520 | 0.118% | 0.0220 |
| `SAGAUSD` | SAGA | 1 | 1 | 0.0128 | 0.000015 | 0.118% | 0.000641 |
| `SAHARAUSD` | SAHARA | 100 | 1 | 0.3791 | 0.000447 | 0.118% | 0.0190 |
| `SEIUSD` | SEI | 10 | 1 | 0.2948 | 0.000348 | 0.118% | 0.0147 |
| `SIGNUSD` | SIGN | 100 | 1 | 0.8954 | 0.001057 | 0.118% | 0.0448 |
| `SIRENUSD` | SIREN | 10 | 1 | 0.2086 | 0.000246 | 0.118% | 0.0104 |
| `SKLUSD` | SKL | 100 | 1 | 0.2298 | 0.000271 | 0.118% | 0.0115 |
| `SKYAIUSD` | SKYAI | 10 | 1 | 0.5064 | 0.000598 | 0.118% | 0.0253 |
| `SOLUSD` | SOL | 1 | 1 | 58.07 | 0.0685 | 0.118% | 0.5807 |
| `SOLVUSD` | SOLV | 100 | 1 | 0.3515 | 0.000415 | 0.118% | 0.0176 |
| `SONICUSD` | SONIC | 10 | 1 | 0.1696 | 0.000200 | 0.118% | 0.008478 |
| `SOONUSD` | SOON | 10 | 1 | 2.316 | 0.002733 | 0.118% | 0.2316 |
| `SOPHUSD` | SOPH | 100 | 1 | 0.0663 | 0.000078 | 0.118% | 0.003315 |
| `SPXUSD` | SPX | 10 | 1 | 2.372 | 0.002799 | 0.118% | 0.1186 |
| `STBLUSD` | STBL | 10 | 1 | 0.1752 | 0.000207 | 0.118% | 0.008762 |
| `STRKUSD` | STRK | 100 | 1 | 3.773 | 0.004453 | 0.118% | 0.1887 |
| `STXUSD` | STX | 1 | 1 | 0.2005 | 0.000237 | 0.118% | 0.0100 |
| `SUIUSD` | SUI | 1 | 1 | 0.5890 | 0.000695 | 0.118% | 0.0295 |
| `SUNUSD` | SUN | 100 | 1 | 1.307 | 0.001542 | 0.118% | 0.0653 |
| `SUSD` | S | 10 | 1 | 0.2472 | 0.000292 | 0.118% | 0.0124 |
| `SUSHIUSD` | SUSHI | 1 | 1 | 0.1320 | 0.000156 | 0.118% | 0.006601 |
| `SWARMSUSD` | SWARMS | 10 | 1 | 0.0647 | 0.000076 | 0.118% | 0.003234 |
| `TACUSD` | TAC | 100 | 1 | 0.0991 | 0.000117 | 0.118% | 0.004955 |
| `TAOUSD` | TAO | 0.01 | 1 | 1.484 | 0.001751 | 0.118% | 0.0742 |
| `TIAUSD` | TIA | 1 | 1 | 0.2381 | 0.000281 | 0.118% | 0.0119 |
| `TLMUSD` | TLM | 10000 | 1 | 7.249 | 0.008554 | 0.118% | 0.3625 |
| `TNSRUSD` | TNSR | 100 | 1 | 1.537 | 0.001814 | 0.118% | 0.0768 |
| `TOWNSUSD` | TOWNS | 100 | 1 | 0.0652 | 0.000077 | 0.118% | 0.003258 |
| `TRBUSD` | TRB | 0.1 | 1 | 1.209 | 0.001426 | 0.118% | 0.0604 |
| `TRUMPUSD` | TRUMP | 0.1 | 1 | 0.0737 | 0.000087 | 0.118% | 0.003685 |
| `TRXUSD` | TRX | 1 | 1 | 0.2724 | 0.000321 | 0.118% | 0.005448 |
| `TSTUSD` | TST | 100 | 1 | 0.9521 | 0.001123 | 0.118% | 0.0476 |
| `UNIUSD` | UNI | 1 | 1 | 3.814 | 0.004501 | 0.118% | 0.0381 |
| `USUALUSD` | USUAL | 10 | 1 | 0.0998 | 0.000118 | 0.118% | 0.004990 |
| `VANAUSD` | VANA | 1 | 1 | 0.6273 | 0.000740 | 0.118% | 0.0314 |
| `VELVETUSD` | VELVET | 10 | 1 | 0.6810 | 0.000804 | 0.118% | 0.0340 |
| `VIRTUALUSD` | VIRTUAL | 1 | 1 | 0.2613 | 0.000308 | 0.118% | 0.0131 |
| `VVVUSD` | VVV | 1 | 1 | 22.17 | 0.0262 | 0.118% | 1.108 |
| `WCTUSD` | WCT | 10 | 1 | 0.2440 | 0.000288 | 0.118% | 0.0122 |
| `WIFUSD` | WIF | 1 | 1 | 0.1133 | 0.000134 | 0.118% | 0.005664 |
| `WLDUSD` | WLD | 1 | 1 | 0.2022 | 0.000239 | 0.118% | 0.0101 |
| `WLFIUSD` | WLFI | 10 | 1 | 0.0650 | 0.000077 | 0.118% | 0.003248 |
| `XAIUSD` | XAI | 10 | 1 | 0.0435 | 0.000051 | 0.118% | 0.002176 |
| `XANUSD` | XAN | 100 | 1 | 0.9185 | 0.001084 | 0.118% | 0.0459 |
| `XLMUSD` | XLM | 1 | 1 | 0.1238 | 0.000146 | 0.118% | 0.006191 |
| `XMRUSD` | XMR | 0.01 | 1 | 3.359 | 0.003964 | 0.118% | 0.1680 |
| `XPLUSD` | XPL | 10 | 1 | 0.2493 | 0.000294 | 0.118% | 0.0125 |
| `XRPUSD` | XRP | 1 | 1 | 0.7876 | 0.000929 | 0.118% | 0.007876 |
| `ZECUSD` | ZEC | 0.1 | 1 | 73.55 | 0.0868 | 0.118% | 3.677 |
| `ZENUSD` | ZEN | 1 | 1 | 3.195 | 0.003771 | 0.118% | 0.1598 |
| `ZKUSD` | ZK | 10 | 1 | 0.0569 | 0.000067 | 0.118% | 0.002845 |
| `ZORAUSD` | ZORA | 100 | 1 | 0.3531 | 0.000417 | 0.118% | 0.0177 |
| `ZROUSD` | ZRO | 1 | 1 | 0.6421 | 0.000758 | 0.118% | 0.0321 |

## TradFi perpetuals (taker 0.02% / 0.01%, 52 products)

| Symbol | Unit | Contract value | Min lot | Notional / lot | Round-trip fee | Fee % | Margin / lot |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `AAOIBUSD` | AAOIB | 0.1 | 1 | 3.510 | 0.001657 | 0.0472% | 0.1404 |
| `AAPLBUSD` | AAPLB | 0.01 | 1 | 3.410 | 0.001610 | 0.0472% | 0.1364 |
| `AMDBUSD` | AMDB | 0.01 | 1 | 4.236 | 0.001999 | 0.0472% | 0.1694 |
| `AMZNBUSD` | AMZNB | 0.01 | 1 | 2.542 | 0.001200 | 0.0472% | 0.1017 |
| `ANTBUSD` | ANTB | 0.1 | 1 | 12.11 | 0.005715 | 0.0472% | 0.4843 |
| `ARMBUSD` | ARMB | 0.01 | 1 | 1.589 | 0.000750 | 0.0472% | 0.0636 |
| `AVGOBUSD` | AVGOB | 0.1 | 1 | 35.49 | 0.0168 | 0.0472% | 1.420 |
| `BABABUSD` | BABAB | 0.1 | 1 | 8.797 | 0.004152 | 0.0472% | 0.3519 |
| `BEBUSD` | BEB | 0.01 | 1 | 1.781 | 0.000840 | 0.0472% | 0.0712 |
| `BMNRBUSD` | BMNRB | 0.1 | 1 | 1.172 | 0.000553 | 0.0472% | 0.0469 |
| `CBRSBUSD` | CBRSB | 0.1 | 1 | 10.60 | 0.005003 | 0.0472% | 0.4240 |
| `COHRBUSD` | COHRB | 0.01 | 1 | 2.605 | 0.001229 | 0.0472% | 0.1042 |
| `COINBUSD` | COINB | 0.01 | 1 | 1.005 | 0.000474 | 0.0472% | 0.0402 |
| `CRCLBUSD` | CRCLB | 0.01 | 1 | 0.4580 | 0.000216 | 0.0472% | 0.0183 |
| `CRWVBUSD` | CRWVB | 0.1 | 1 | 4.137 | 0.001953 | 0.0472% | 0.1655 |
| `DELLBUSD` | DELLB | 0.01 | 1 | 3.041 | 0.001436 | 0.0472% | 0.1217 |
| `DRAMBUSD` | DRAMB | 0.1 | 1 | 4.073 | 0.001923 | 0.0472% | 0.1629 |
| `EWYBUSD` | EWYB | 0.1 | 1 | 14.31 | 0.006754 | 0.0472% | 0.5724 |
| `GOOGLBUSD` | GOOGLB | 0.01 | 1 | 2.722 | 0.001285 | 0.0472% | 0.1089 |
| `HOODBUSD` | HOODB | 0.1 | 1 | 6.885 | 0.003250 | 0.0472% | 0.2754 |
| `INTCBUSD` | INTCB | 0.1 | 1 | 5.489 | 0.002591 | 0.0472% | 0.2196 |
| `KORUBUSD` | KORUB | 1 | 1 | 6.740 | 0.003181 | 0.0472% | 0.2696 |
| `LITEBUSD` | LITEB | 0.01 | 1 | 5.801 | 0.002738 | 0.0472% | 0.2320 |
| `METABUSD` | METAB | 0.01 | 1 | 6.924 | 0.003268 | 0.0472% | 0.2770 |
| `MRNABUSD` | MRNAB | 0.1 | 1 | 23.67 | 0.0112 | 0.0472% | 0.9470 |
| `MRVLBUSD` | MRVLB | 0.1 | 1 | 15.02 | 0.007087 | 0.0472% | 0.6006 |
| `MSFTBUSD` | MSFTB | 0.01 | 1 | 4.425 | 0.002089 | 0.0472% | 0.1770 |
| `MSTRBUSD` | MSTRB | 0.1 | 1 | 6.303 | 0.002975 | 0.0472% | 0.2521 |
| `MUBUSD` | MUB | 0.01 | 1 | 7.703 | 0.003636 | 0.0472% | 0.3081 |
| `MUUBUSD` | MUUB | 0.1 | 1 | 1.410 | 0.000666 | 0.0472% | 0.0564 |
| `MVLLBUSD` | MVLLB | 0.1 | 1 | 0.8673 | 0.000409 | 0.0472% | 0.0347 |
| `NBISBUSD` | NBISB | 0.1 | 1 | 8.613 | 0.004066 | 0.0472% | 0.3445 |
| `NVDABUSD` | NVDAB | 0.01 | 1 | 1.285 | 0.000607 | 0.0472% | 0.0514 |
| `OILUSD` | OIL | 0.1 | 1 | 12.92 | 0.006099 | 0.0472% | 0.5168 |
| `ORCLBUSD` | ORCLB | 0.1 | 1 | 9.879 | 0.004663 | 0.0472% | 0.3952 |
| `PAXGUSD` | PAXG | 0.001 | 1 | 3.706 | 0.000875 | 0.0236% | 0.0371 |
| `PLTRBUSD` | PLTRB | 0.1 | 1 | 18.07 | 0.008527 | 0.0472% | 0.7226 |
| `QQQBUSD` | QQQB | 0.01 | 1 | 6.433 | 0.003036 | 0.0472% | 0.2573 |
| `RKLBBUSD` | RKLBB | 0.1 | 1 | 5.669 | 0.002676 | 0.0472% | 0.2268 |
| `SILVERUSD` | SILVER | 0.1 | 1 | 4.385 | 0.001035 | 0.0236% | 0.0877 |
| `SKHYBUSD` | SKHYB | 0.1 | 1 | 12.93 | 0.006104 | 0.0472% | 0.5173 |
| `SLVONUSD` | SLVON | 0.1 | 1 | 3.962 | 0.000935 | 0.0236% | 0.0792 |
| `SNDKBUSD` | SNDKB | 0.01 | 1 | 0.8640 | 0.000408 | 0.0472% | 0.0346 |
| `SNXXBUSD` | SNXXB | 1 | 1 | 14.88 | 0.007022 | 0.0472% | 0.5951 |
| `SOXLBUSD` | SOXLB | 0.1 | 1 | 3.463 | 0.001634 | 0.0472% | 0.1385 |
| `SPCXBUSD` | SPCXB | 0.01 | 1 | 1.459 | 0.000689 | 0.0472% | 0.0584 |
| `SPYBUSD` | SPYB | 0.01 | 1 | 7.078 | 0.003341 | 0.0472% | 0.2831 |
| `TQQQBUSD` | TQQQB | 0.1 | 1 | 4.665 | 0.002202 | 0.0472% | 0.1866 |
| `TSLABUSD` | TSLAB | 0.01 | 1 | 3.532 | 0.001667 | 0.0472% | 0.1413 |
| `TSMBUSD` | TSMB | 0.01 | 1 | 3.335 | 0.001574 | 0.0472% | 0.1334 |
| `WDCBUSD` | WDCB | 0.01 | 1 | 3.063 | 0.001446 | 0.0472% | 0.1225 |
| `XAUTUSD` | XAUT | 0.001 | 1 | 3.712 | 0.000876 | 0.0236% | 0.0371 |

## Spot (INR quoted)

Four spot pairs are listed. Delta spot accepts **fractional** quantities, and the
product record exposes no `min_order_size`, so this page does not claim a
minimum lot for them — unlike a perpetual, "1 contract" is not the smallest
order.

| Symbol | Unit | Fee per side | Round trip incl. GST | Last price (INR) |
| --- | --- | ---: | ---: | ---: |
| `BTC_INR` | BTC | 0.10% | **0.236%** | 4,922,300.50 |
| `ETH_INR` | ETH | 0.10% | **0.236%** | 150,702.00 |
| `SOL_INR` | SOL | 0.10% | **0.236%** | 5,932.35 |
| `XRP_INR` | XRP | 0.10% | **0.236%** | 80.39 |

Spot commission is higher than the perpetual tier, and the fee is proportional
to the INR notional you choose — there is no fixed per-lot cost.

## Options

The other 1115 live products are options (`call_options`,
`put_options`, `move_options`). They are also whole contracts with a minimum
of 1, but the premium — and therefore the fee — depends on strike and expiry
rather than one mark price, so they are excluded from the tables above. Each
has its own `contract_value` and the same per-side commission rule.

## Refreshing this page

Both endpoints are public, so the table regenerates without credentials. The
catalogue is paginated and the **first page is entirely options**, which is why
a single request never shows a perpetual:

```python
import httpx

BASE = "https://api.india.delta.exchange"

def all_products():
    after, rows = None, []
    while True:
        params = {"page_size": 200}
        if after:
            params["after"] = after
        doc = httpx.get(BASE + "/v2/products", params=params, timeout=30).json()
        rows.extend(doc.get("result") or [])
        after = (doc.get("meta") or {}).get("after")
        if not after:
            return rows

perps = [p for p in all_products() if p["contract_type"] == "perpetual_futures"]
```

### Known adapter limitation

`DeltaMarketData.symbols()` requests `page_size=200` and does not follow
`meta.after`, so it only ever sees the first 200 products — all options. That is
why `broker.symbols()` does not list `BTCUSD` even though it is live. Direct
`_product(symbol)` lookups are unaffected and are what order placement uses.
Widening `symbols()` to paginate is a separate fix.

## Caveats

- **Rates are pre-tax.** Multiply by 1.18 for GST. That factor is confirmed
  against one live `BTCUSD` fill; the same treatment is assumed for the rest.
- **Notional is a snapshot.** Any row whose `contract_value` is in the
  underlying's unit reprices with the market, and the fee moves with it.
- **Maker fills do not cost less here.** For these products `maker` equals
  `taker`, so a limit fill saves only the spread, not the commission.
- **Funding is excluded.** Perpetuals pay or receive funding each interval
  (8h for the majors). Holding across funding can cost more than the entire
  round-trip fee.
- **Liquidation penalty is excluded.** Product specs carry an
  `isolated_liq_penalty_factor` (for example 0.002) charged on a forced close.
- These are venue parameters, not a profitability claim.
