import datetime as dt, json, os, random, tempfile, xml.etree.ElementTree as X
import robot as r
n = bad = 0
def ok(good, name):
    global n, bad
    n += 1
    if not good: bad += 1; print("BAD", name)
T = dt.date(2026, 12, 30); D = dt.timedelta(days=1)
def line(f, days=1000, end=T): return {end - (days - 1 - i) * D: f(i) for i in range(days)}
g = random.Random(1); w = [100.0]
for _ in range(999): w.append(w[-1] * (1 + g.gauss(0, .02)))
walk = line(lambda i: w[i]); h = r.our_index(walk)
ok(all(0 <= v <= 100 for v in h.values()), "0 to 100"); ok(max(h) == T, "ends today")
cut = {d: v for d, v in walk.items() if d <= T - 100 * D}
ok(all(abs(r.our_index(cut)[d] - h[d]) < 1e-9 for d in list(r.our_index(cut))[-100:]), "the future never changes the past")
ok(all(abs(r.our_index({d: 7 * v for d, v in walk.items()})[d] - h[d]) < 1e-6 for d in h), "the size of the price does not matter")
crash, boom = dict(walk), dict(walk)
for i in range(10): crash[T - i * D] = w[-1] * (.4 - .02 * (9 - i) * -1); boom[T - i * D] = w[-1] * (4 - .1 * i)
ok(r.our_index(crash)[T] < 5 and r.our_index(boom)[T] > 80, "crash is cold, boom is hot")
ok(abs(r.our_index(line(lambda i: 100.0))[T] - 50) < 1e-9, "a flat market is 50")
ok(r.our_index(line(lambda i: 1.0 + i, 500)) == {}, "too short a history: nothing")
week = {d: v for d, v in walk.items() if d.weekday() < 5}; ok(len(r.every_day(week)) == (max(week) - min(week)).days + 1, "weekends are filled")
ok(abs(r.mayer(line(lambda i: 5.0))[T] - 1) < 1e-12, "mayer"); ok(r.rank([1, 2, 3, 4], 2.5) == 50 and r.rank([1, 2], 0) == 0 and r.rank([1, 2], 9) == 100, "rank")
for v, word in ((0, "Extreme fear"), (24, "Extreme fear"), (25, "Fear"), (50, "Neutral"), (56, "Greed"), (75, "Greed"), (76, "Extreme greed"), (100, "Extreme greed")): ok(r.scale(v, r.FEAR) == word, f"word {v}")
good = dict(fear=lambda: line(lambda i: 10.0, 400), bitcoin=lambda: walk, dominance=lambda: 54.3, gold=lambda: walk)
def broken(): raise OSError("off")
with tempfile.TemporaryDirectory() as t:
    A = "https://example.org/mood/"; now = dt.datetime(2026, 12, 30, 9, tzinfo=dt.timezone.utc); o = t + "/o"
    ok(r.main(t + "/d", o, A, now, good) == 0 and r.main(t + "/d", o, A, now, good) == 0, "runs")
    items = X.parse(o + "/feed.xml").findall(".//item"); ok(len(items) == 1, "run twice: still one post a day")
    ok(all(os.path.exists(o + "/" + p) for p in json.load(open(t + "/d/posts.json"))[0]["pictures"]), "pictures")
    for name in good:
        ok(r.main(t + "/d", o, A, now + D, dict(good, **{name: broken})) == 0, "one source is silent: " + name)
    last = X.parse(o + "/feed.xml").findall(".//item")[0].find("description").text; ok("Gold: Market" not in last and "Market Sentiment" not in last and "Bitcoin: Mayer" in last, "a silent source is left out")
    before = open(o + "/feed.xml").read(); ok(r.main(t + "/d", o, A, now + 2 * D, {k: broken for k in good}) == 1 and open(o + "/feed.xml").read() == before, "all silent: nothing is made up")
    old = dict(good, gold=lambda: {d - 30 * D: v for d, v in walk.items()}); r.main(t + "/d", o, A, now + D, old); ok("Gold: Market" not in X.parse(o + "/feed.xml").findall(".//item")[0].find("description").text, "old prices are not passed off as today's")
    r.card = r.history = lambda *a: open(a[-1], "w").close(); r.KEEP = 3
    for i in range(3, 9): r.main(t + "/d", o, A, now + i * D, {k: (lambda v=v, i=i: v() if k == "dominance" else {d + i * D: x for d, x in v().items()}) for k, v in good.items()})
    ok(len(X.parse(o + "/feed.xml").findall(".//item")) == 3 and len([p for p in os.listdir(o) if p.endswith(".png")]) <= 8, "old posts and pictures go")
print("robot checks", n, "bad", bad)
