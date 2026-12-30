"""Market Mood: one short daily post about bitcoin and gold, as an RSS feed with pictures.

Usage: robot.py <data folder> <output folder> <public address of the output folder> [latest.json of the CBBI program]
"""
import bisect
import datetime as dt
import json
import os
import sys
import urllib.request
from email.utils import format_datetime
from xml.sax.saxutils import escape

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

AGENT = "market-mood-robot/0.1"
HOME = "https://github.com/nullnullseven/market-mood"
YEAR, AVERAGE, MONTH, WEEK, LEAST = 365, 200, 30, 7, 250
KEEP = 60
NOT_ADVICE = "Not financial advice."
DAY = dt.timedelta(days=1)


def load(url, tries=2):
    for left in range(tries, 0, -1):
        try:
            request = urllib.request.Request(url, headers={"User-Agent": AGENT})
            with urllib.request.urlopen(request, timeout=20) as answer:
                return answer.read(8 << 20).decode("utf-8")
        except Exception:
            if left == 1:
                raise


def day(seconds):
    return dt.datetime.fromtimestamp(int(seconds), dt.timezone.utc).date()


def bitcoin():
    start = dt.date.today() - 3 * YEAR * DAY
    text = load("https://community-api.coinmetrics.io/v4/timeseries/asset-metrics?assets=btc&metrics=PriceUSD"
                f"&frequency=1d&page_size=10000&start_time={start}")
    return {dt.date.fromisoformat(row["time"][:10]): float(row["PriceUSD"]) for row in json.loads(text)["data"]}


def gold():
    answer = json.loads(load("https://api.kraken.com/0/public/OHLC?pair=PAXGUSD&interval=1440"))["result"]
    rows = next(value for name, value in answer.items() if name != "last")
    return {day(row[0]): float(row[4]) for row in rows[:-1]}


def fear_and_greed():
    rows = json.loads(load("https://api.alternative.me/fng/?limit=400"))["data"]
    return {day(row["timestamp"]): float(row["value"]) for row in rows}


def cycle(path):
    with open(path, encoding="utf-8") as file:
        return {day(seconds): 100 * value for seconds, value in json.load(file)["Confidence"].items() if value is not None}


def dominance():
    return float(json.loads(load("https://api.coingecko.com/api/v3/global"))["data"]["market_cap_percentage"]["btc"])


def every_day(prices):
    """Closed days keep the last price, so that all markets are measured over the same number of days."""
    days, date, last = [], min(prices), None
    while date <= max(prices):
        last = prices.get(date, last)
        days.append((date, last))
        date += DAY
    return days


def rank(past, value):
    past = sorted(past)
    return 100 * (bisect.bisect_left(past, value) + bisect.bisect_right(past, value)) / 2 / len(past)


def our_index(prices):
    """Our Market Sentiment, 0 is fear, 100 is greed: three plain questions, each compared with the last year of the same market only."""
    days = every_day(prices)
    values = [value for _, value in days]
    parts = []
    for i in range(YEAR - 1, len(values)):
        now = values[i]
        parts.append((now / (sum(values[i - AVERAGE + 1:i + 1]) / AVERAGE) - 1,
                      now / values[i - MONTH] - 1,
                      now / max(values[i - YEAR + 1:i + 1]) - 1))
    raw = []
    for i in range(LEAST, len(parts)):
        past = parts[max(0, i - YEAR):i]
        raw.append((days[i + YEAR - 1][0], sum(rank([row[k] for row in past], parts[i][k]) for k in range(3)) / 3))
    return {raw[i][0]: sum(value for _, value in raw[i - WEEK + 1:i + 1]) / WEEK for i in range(WEEK - 1, len(raw))}


def mayer(prices):
    days = every_day(prices)
    values = [value for _, value in days]
    return {days[i][0]: values[i] / (sum(values[i - AVERAGE + 1:i + 1]) / AVERAGE) for i in range(AVERAGE - 1, len(values))}


def scale(value, words):
    return next(word for limit, word in words if value < limit or limit is None)


FEAR = ((25, "Extreme fear"), (46, "Fear"), (55, "Neutral"), (76, "Greed"), (1000, "Extreme greed"))
MAYER = ((0.8, "Well below average"), (0.97, "Below average"), (1.03, "Around average"), (1.5, "Above average"), (1000, "Far above average"))
CYCLE = ((20, "Low in its cycle range"), (40, "Lower part of its range"), (60, "Middle of its range"), (80, "Upper part of its range"), (1000, "High in its cycle range"))


def before(series, days):
    date = max(series) - days * DAY
    return next((series[date - back * DAY] for back in range(5) if date - back * DAY in series), None)


def color(share):
    stops = ((0, (59, 130, 196)), (0.5, (226, 178, 62)), (1, (214, 84, 60)))
    for (a, first), (b, second) in zip(stops, stops[1:]):
        if share <= b:
            part = (share - a) / (b - a)
            return tuple((x + (y - x) * part) / 255 for x, y in zip(first, second))


PAPER, INK, SOFT, LINE = "#FFFFFF", "#17212B", "#6B7885", "#E4E8EC"


def card(rows, date, path):
    height = 1.5 + 1.32 * len(rows) + 0.6
    figure = plt.figure(figsize=(8, height), dpi=135, facecolor=PAPER)
    axes = figure.add_axes([0, 0, 1, 1])
    axes.set_xlim(0, 8)
    axes.set_ylim(0, height)
    axes.axis("off")
    axes.text(0.5, height - 0.68, "Market Mood", fontsize=27, weight="bold", color=INK, va="center")
    axes.text(7.5, height - 0.68, f"{date:%B} {date.day}, {date.year}", fontsize=15, color=SOFT, va="center", ha="right")
    y = height - 1.5
    for row in rows:
        axes.text(0.5, y, row["name"], fontsize=17, weight="bold", color=INK, va="center")
        axes.text(7.5, y - 0.12, row["number"], fontsize=27, weight="bold", color=INK, va="center", ha="right")
        axes.text(0.5, y - 0.33, row["word"], fontsize=14, color=SOFT, va="center")
        share = min(1, max(0, row["share"]))
        axes.add_patch(FancyBboxPatch((0.5, y - 0.74), 7, 0.12, boxstyle="round,pad=0,rounding_size=0.06", fc=LINE, ec="none"))
        if row.get("plain"):
            axes.add_patch(FancyBboxPatch((0.5, y - 0.74), max(0.12, 7 * share), 0.12, boxstyle="round,pad=0,rounding_size=0.06", fc="#8A97A3", ec="none"))
        else:
            axes.plot([0.56 + 6.88 * share], [y - 0.68], "o", ms=17, mfc=color(share), mec=PAPER, mew=2.5)
        y -= 1.32
    axes.text(0.5, 0.36, NOT_ADVICE, fontsize=12, color=SOFT, va="center")
    figure.savefig(path, facecolor=PAPER)
    plt.close(figure)


def history(lines, path):
    figure, axes = plt.subplots(len(lines), 1, figsize=(8, 2.35 * len(lines) + 1.4), dpi=135, facecolor=PAPER, sharex=True)
    figure.subplots_adjust(left=0.08, right=0.9, top=1 - 1.35 / (2.35 * len(lines) + 1.4), bottom=0.07, hspace=0.5)
    figure.text(0.08, 1 - 0.5 / (2.35 * len(lines) + 1.4), "The last 12 months, 0 to 100", fontsize=21, weight="bold", color=INK, va="center")
    end = max(max(series) for _, series in lines)
    for ax, (name, series) in zip(axes, lines):
        dates = [date for date in sorted(series) if date > end - YEAR * DAY]
        values = [series[date] for date in dates]
        ax.plot(dates, values, color="#3B82C4", lw=2)
        ax.plot(dates[-1:], values[-1:], "o", color="#3B82C4", ms=7)
        ax.annotate(f"{values[-1]:.0f}", (dates[-1], values[-1]), xytext=(9, 0), textcoords="offset points", fontsize=17, weight="bold", color=INK, va="center")
        ax.set_title(name, loc="left", fontsize=15, color=INK, weight="bold")
        ax.set_ylim(-3, 103)
        ax.set_yticks([0, 50, 100])
        ax.grid(axis="y", color=LINE)
        ax.tick_params(colors=SOFT, labelsize=12, length=0)
        ax.xaxis.set_major_locator(matplotlib.dates.MonthLocator(interval=2))
        ax.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%b"))
        for side in ax.spines.values():
            side.set_visible(False)
    figure.savefig(path, facecolor=PAPER)
    plt.close(figure)


def ago(series, digits=0):
    parts = [(name, before(series, days)) for name, days in (("a day earlier", 1), ("a week earlier", 7), ("a month earlier", 30))]
    return ", ".join(f"{name} {value:.{digits}f}" for name, value in parts if value is not None)


def collect(sources, errors):
    data = {}
    for name, source in sources.items():
        try:
            data[name] = source()
        except Exception as error:
            errors.append(f"{name}: {type(error).__name__} {error}")
    return data


def fresh(series, today, days):
    return bool(series) and 0 <= (today - max(series)).days <= days


def build(data, today, cbbi=None):
    rows, texts, lines, credit = [], [], [], []

    def add(name, series, number, word, share, digits=0, note="", source=""):
        rows.append(dict(name=name, number=number, word=word + source, share=share))
        late = max(series)
        when = f" (as of {late:%b} {late.day})" if (today - late).days > 1 else ""
        texts.append(f"{name}: {number}. {word}{when}. {ago(series, digits)[:1].upper()}{ago(series, digits)[1:]}.{note}")

    fear = data.get("fear")
    if fresh(fear, today, 2):
        value = fear[max(fear)]
        add("Bitcoin: Fear & Greed", fear, f"{value:.0f}", scale(value, FEAR), value / 100, note=" Source: Alternative.me.", source="  ·  Source: Alternative.me")
        lines.append(("Bitcoin: Fear & Greed (Alternative.me)", fear))
    if fresh(cbbi, today, 3):
        value = cbbi[max(cbbi)]
        add("Bitcoin: CBBI", cbbi, f"{value:.0f}", scale(value, CYCLE), value / 100, note=" Calculated with the open CBBI program.")
        lines.append(("Bitcoin: CBBI", cbbi))
    btc = data.get("bitcoin")
    if fresh(btc, today, 3) and len(btc) >= AVERAGE:
        ratio = mayer(btc)
        value = ratio[max(ratio)]
        add("Bitcoin: Mayer Multiple", ratio, f"{value:.2f}", scale(value, MAYER), (value - 0.5) / 2, 2, " The price divided by its 200-day average.")
        credit.append("bitcoin price: Coin Metrics")
    share = data.get("dominance")
    if share is not None and 0 < share < 100:
        rows.append(dict(name="Bitcoin: Dominance", number=f"{share:.1f}%", word="Share of the crypto market  ·  Powered by CoinGecko", share=share / 100, plain=True))
        texts.append(f"Bitcoin: Dominance: {share:.1f}%. This is bitcoin's share of the whole crypto market. Powered by CoinGecko.")
    prices = data.get("gold")
    mood = our_index(prices) if fresh(prices, today, 5) else {}
    if mood:
        name, value = "Gold: Market Sentiment (our index)", mood[max(mood)]
        add(name, mood, f"{value:.0f}", scale(value, FEAR), value / 100)
        lines.append((name, mood))
        credit.append("gold price: the PAXG token on Kraken")
        texts.append("Market Sentiment for gold is our own index, from 0 (fear) to 100 (greed). It looks only at prices: the distance from the 200-day average, the change over a month "
                     "and the distance from the year's high, compared with the last year of the same market and averaged over a week.")
    if credit:
        joined = "; ".join(credit)
        texts.append(f"{joined[0].upper()}{joined[1:]}.")
    texts.append(f"These numbers describe today, not tomorrow. {NOT_ADVICE}")
    return rows, texts, lines


def feed(posts, address):
    items = []
    for post in posts:
        pictures = "".join(f'<img src="{escape(address + name)}">' for name in post["pictures"])
        body = "".join(f"<p>{escape(text)}</p>" for text in post["texts"]) + pictures
        date = dt.datetime.fromisoformat(post["time"])
        media = "".join(f'<media:content url="{escape(address + name)}" medium="image" type="image/png"/>' for name in post["pictures"])
        items.append(f"<item><title>{escape(post['title'])}</title><guid isPermaLink=\"false\">market-mood-{post['date']}</guid>"
                     f"<pubDate>{format_datetime(date)}</pubDate><description>{escape(body)}</description>{media}</item>")
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0" xmlns:media="http://search.yahoo.com/mrss/"><channel><title>Market Mood</title>'
            f"<link>{HOME}</link><description>One short daily post about bitcoin and gold</description>"
            + "\n".join(items) + "</channel></rss>\n")


def main(folder, out, address, now=None, sources=None, cbbi=None):
    now = now or dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
    today, errors = now.date(), []
    os.makedirs(out, exist_ok=True)
    os.makedirs(folder, exist_ok=True)
    data = collect(sources or dict(fear=fear_and_greed, bitcoin=bitcoin, dominance=dominance, gold=gold), errors)
    data.update(collect(dict(cbbi=lambda: cycle(cbbi)) if cbbi else {}, errors))
    rows, texts, lines = build(data, today, data.get("cbbi"))
    for error in errors:
        print("no answer:", error)
    if len(rows) < 3:
        print("too little data today, nothing is published")
        return 1
    names = [f"mood-{today}.png"] + ([f"year-{today}.png"] if len(lines) > 1 else [])
    card(rows, today, os.path.join(out, names[0]))
    if len(lines) > 1:
        history(lines, os.path.join(out, names[1]))
    path = os.path.join(folder, "posts.json")
    posts = json.load(open(path)) if os.path.exists(path) else []
    posts = [post for post in posts if post["date"] != str(today)]
    posts.insert(0, dict(date=str(today), time=now.isoformat(), title=f"Market Mood, {today:%B} {today.day}", texts=texts, pictures=names))
    for old in posts[KEEP:]:
        for name in old["pictures"]:
            if os.path.exists(os.path.join(out, name)):
                os.remove(os.path.join(out, name))
    posts = posts[:KEEP]
    for target, text in ((path, json.dumps(posts, indent=1)), (os.path.join(out, "feed.xml"), feed(posts, address))):
        with open(target + ".new", "w", encoding="utf-8") as file:
            file.write(text)
        os.replace(target + ".new", target)
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:4], cbbi=sys.argv[4] if len(sys.argv) > 4 else None))
