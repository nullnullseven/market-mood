# Market Mood

One short post a day about bitcoin and gold, with pictures. No ads, no accounts, no tracking: it is a plain RSS feed that any news reader can open.

**Feed address:** `https://nullnullseven.github.io/market-mood/feed.xml`

## What is inside

| Number | What it means | Source |
|---|---|---|
| Bitcoin: Fear & Greed | 0 is extreme fear, 100 is extreme greed | [Alternative.me](https://alternative.me/crypto/fear-and-greed-index/) |
| Bitcoin: CBBI | where bitcoin is in its long cycle, 0 to 100 | calculated here with the open [CBBI program](https://github.com/Zaczero/CBBI) |
| Bitcoin: Mayer Multiple | the price divided by its 200-day average | price from Coin Metrics |
| Bitcoin: Dominance | bitcoin's share of the whole crypto market | [Powered by CoinGecko](https://www.coingecko.com/) |
| Gold: Market Sentiment (our index) | 0 is fear, 100 is greed | price of the PAXG token on Kraken |

Our gold index looks only at prices: the distance from the 200-day average, the change over a month and the distance from the year's high. Each is compared with the last year of the same market, and the result is averaged over a week.

If a source does not answer, its line is left out that day. Nothing is made up.

## How it works

GitHub runs `robot.py` once a day. It downloads public numbers, draws two pictures and writes the feed. There are no passwords or keys here.

`cbbi.patch` changes two things in the CBBI program: it introduces itself honestly to the websites it asks, and it does not take ready numbers from the CBBI website.

## Please note

These numbers describe today, not tomorrow. This is not financial advice. The feed is free and non-commercial, and it is not affiliated with any of the sources. The data belongs to its owners.

The code is under the [GNU AGPL v3](LICENSE), the same license as the CBBI program.
