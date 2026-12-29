# Interview prep · AI Weather Quest

How to use this page: answer each question out loud in under 90 seconds, then open the model answer. Interviewers ask "why?" next, so practise the reason, not only the fact.

> **Read this first.** This is a **station proxy**, not the ECMWF gridded task. It uses NOAA daily highs at single US weather stations, not the gridded fields the competition scores, and none of the numbers is a leaderboard score. The skill found is close to zero. The New York years had already been studied before the six-station check, so that check is not fully fresh.

Words used on this page:
- **Climatology**: the long-run odds for that time of year. Here it means "20% for each of five categories".
- **Analogue forecast**: find past years whose recent weather looked like now, and see what happened next in those years.
- **RPS (ranked probability score)**: an error score for forecasts over ordered categories. Lower is better.
- **Lead**: how many days ahead the forecast is made.

## Whole project in one picture

```mermaid
flowchart LR
    A["Data<br/>NOAA daily highs,<br/>New York + six US stations"] --> B["Target<br/>weekly mean high,<br/>5 categories from<br/>the prior 30 years"]
    B --> C["Method<br/>24 analogue years,<br/>mixed 25% with<br/>climatology"]
    C --> D["Evaluation<br/>RPS vs climatology,<br/>paired, resample<br/>whole years"]
    D --> E["Result<br/>New York: +0.0004, not better<br/>Six stations, day 19:<br/>-0.00076, 5 of 6 better<br/>Day 26: not proven"]
    E --> F["Lesson<br/>climatology is hard to beat<br/>3-4 weeks ahead"]
```

## 60-second pitch

> I tested whether a simple forecast can beat climatology three to four weeks ahead. That is the question of the ECMWF AI Weather Quest. I did not use the real gridded data. I used NOAA daily highs at single US stations as a proxy. My forecast was an analogue method: take the 24 past years whose recent weather looked most like now, and see what happened next. Alone, it was worse than climatology. So I mixed 25% of it with 75% climatology, chose those settings on old years, and tested on later years. In New York the mix was still slightly worse. On six stations at days 19-25 it was a tiny bit better, -0.00076 in RPS, with 5 of 6 stations better. But New York had already been looked at, and at days 26-32 the gain was not clear. The main lesson: climatology is a strong baseline, and an honest test is worth more than a good-looking number.

## Likely interview questions

1. What is the ranked probability score, and why use it here instead of accuracy?
   > *your answer*

   <details><summary>Model answer</summary>

   The forecast is a set of probabilities over five ordered categories, from "much colder than usual" to "much warmer". RPS adds up the cumulative probabilities and compares them with the truth at each category boundary, then sums the squared errors. So a forecast that is "one category off" is punished less than one that is "four categories off". Accuracy would ignore both the order and the probabilities. In the tiny demo, an even 20% guess scores 0.4 when the middle category happens, and a confident correct guess scores 0.1. Lower is better.

   </details>

2. Why is climatology such a strong baseline three to four weeks ahead?
   > *your answer*

   <details><summary>Model answer</summary>

   This far ahead, the day-to-day weather signal is mostly gone. What is left is weak: slow patterns in the ocean or the atmosphere. Climatology never makes a confident mistake, and RPS punishes confident mistakes hard. Here the analogue forecast alone scored 0.8298 on six stations at day 19, while climatology scored 0.8271. So "say the usual odds" won against "trust the past years".

   </details>

3. The analogue forecast alone was worse than climatology. Why do you think it failed?
   > *your answer*

   <details><summary>Model answer</summary>

   Two reasons. First, the probabilities come from only 24 past years, so they are noisy: by chance, one category can get many votes. That noise makes the forecast over-confident. Second, "the last week looked similar" is a weak signal 19 to 29 days ahead. In New York at day 22 the analogue forecast scored 0.8045 against 0.7976 for climatology. A noisy, confident forecast loses to a calm one under RPS.

   </details>

4. Why mix the analogue forecast with climatology? Isn't that just making it weaker?
   > *your answer*

   <details><summary>Model answer</summary>

   It is shrinkage: pulling a noisy estimate toward a safe default. It trades a little signal for a big cut in noise. It is the same idea as regularisation in a model. The 25% mix was always less bad than the analogues alone: on six stations at day 19 it went from 0.8298 to 0.8263, which is just below climatology at 0.8271. The mix weight was chosen on development years, not on the test years.

   </details>

5. How did you choose 24 analogues and the 25% mix, and why does that matter?
   > *your answer*

   <details><summary>Model answer</summary>

   I tried a small grid of settings on the New York development years 1991-2005 (765 weekly forecasts) and kept the best one. Both leads picked 24 analogues and a 25% mix. Then I scored once on the test years 2006-2025 (1020 weekly forecasts). If you choose settings on the test years, the test score is too optimistic, because you picked the setting that got lucky there. For the six-station check I did not search again: I reused 24 and 25%.

   </details>

6. Why compare the mix and climatology on the same weeks, and why resample whole years?
   > *your answer*

   <details><summary>Model answer</summary>

   Paired: some weeks are simply harder for every forecast. Looking at the difference on the same weeks removes that shared noise, so a small real difference is easier to see. Whole years: weeks in the same year are related, for example by a warm winter. If I resampled single weeks, I would pretend to have more independent data than I have, and the interval would be too narrow. So the bootstrap draws whole years, with replacement, and averages the paired difference.

   </details>

7. Is -0.00076 at days 19-25 a real improvement?
   > *your answer*

   <details><summary>Model answer</summary>

   It is weak evidence, not proof of useful skill. The 95% interval is -0.00150 to -0.00006, so its upper end is only just below zero. Three things make me careful. The gain is tiny next to a score of about 0.83. I looked at two windows, so one of them could pass by chance. And New York, one of the six stations, was already studied, so the test is not fully fresh. At days 26-32 the interval, -0.00115 to +0.00035, includes zero: not proven.

   </details>

8. New York did not improve. Why, and what did you do with that result?
   > *your answer*

   <details><summary>Model answer</summary>

   In New York the mix was slightly worse than climatology at both leads: +0.0004 RPS at day 22 and at day 29. Both intervals include zero, and the mix beat climatology in only 8 of the 20 test years. So the honest reading is "no skill at this station". I kept the result in the README and logged it under "did not work" instead of hiding it. In the six-station check New York was again the station going the wrong way at day 19 (+0.00065).

   </details>

9. Where could future information leak into this kind of forecast?
   > *your answer*

   <details><summary>Model answer</summary>

   Three places. The category edges: they must come from years before the forecast year, or the edges "know" the outcome. The analogue pool: past years must end before the issue date. And the current state: the "last week" used to find analogues must be fully observed on the issue date. The code asserts that every past week ends before the issue date. A test changes all data after the issue date and checks that the analogue part of the forecast does not move. The first version of that test was too weak: its toy target was already in the top category, so the change could not show up. I made the test harder so a leak would be caught.

   </details>

10. Why is this not a competition score?
    > *your answer*

    <details><summary>Model answer</summary>

    The competition scores gridded fields from ECMWF data over the whole globe, with its own evaluator. I used daily highs at a few stations, with my own scorer. The method can carry over, but the numbers cannot be compared with the leaderboard. That is why the README says "station proxy" in its first lines. The next honest step is to score gridded cell means with the official ECMWF evaluator.

    </details>

11. Why does climatology score 0.7976 in New York but 0.8271 on six stations, if it is the same 20% guess?
    > *your answer*

    <details><summary>Model answer</summary>

    With a fixed 20% guess, the score depends only on which category happened. The middle category is cheap (0.4 in the demo); the two outer categories cost much more. So a higher climatology score means the outcomes fell in the outer categories more often than one in five. One possible cause is a warming trend: the edges come from the prior 30 years, so recent weeks land in "much warmer" more often. I have not checked this, so I would call it a hypothesis.

    </details>

12. Why resample the six stations together, year by year, instead of each station on its own?
    > *your answer*

    <details><summary>Model answer</summary>

    Stations share weather in the same year. A cold winter can hit Chicago and New York at once. If I resampled each station separately, I would treat them as independent and the interval would be too narrow. So each bootstrap draw picks whole years and keeps all six stations of that year together. Each station gets equal weight in the average.

    </details>

13. What would you do next, and what result would change your mind?
    > *your answer*

    <details><summary>Model answer</summary>

    First, keep a new set of stations and a new reserved period that I have never looked at. Then run the same fixed recipe, 24 analogues and a 25% mix, without any new tuning. If the days 19-25 gain shows up again with an interval below zero, I would believe it more. If it disappears, I would drop the analogue idea. After that, move to gridded data and the official ECMWF evaluator, because only that is comparable with the competition.

    </details>

## Bugs to find

These bugs were **planted for practice** in short snippets adapted from `scripts/weekly.py`, `scripts/panel.py` and `src/ai_weather_quest/baseline.py`. The real code does not have them.

**Bug 1: category edges**

```python
def examples(data, year, lead):
    for offset in range(0, 357, 7):
        target = date(year, 1, 1) + timedelta(days=offset)
        pool = []
        for prior in range(year - 30, year + 1):
            when = date(prior, 1, 1) + timedelta(days=offset)
            pool.append(weekly(data, when))
        edges = np.quantile(pool, [.2, .4, .6, .8])
        truth = weekly(data, target)
        yield np.searchsorted(edges, truth)
```

Hint: which years go into the pool?

<details><summary>Answer</summary>

`range(year - 30, year + 1)` includes the target year itself. The target week is in the pool, so the category edges already contain the answer. That is leakage. The real code uses `range(year - 30, year)` and asserts that each past week ends before the issue date.

</details>

**Bug 2: the ranked score**

```python
def ranked_score(probabilities, observed):
    cumulative = score = 0.0
    for boundary, probability in enumerate(probabilities[:-1]):
        cumulative += probability
        score += (cumulative - int(observed < boundary)) ** 2
    return score
```

Hint: run it on an even 20% guess when the middle category happens. What should it give?

<details><summary>Answer</summary>

It should be `observed <= boundary`. The truth's cumulative value at a boundary is 1 once the observed category is at or below that boundary. With `<`, the truth is shifted by one category (an off-by-one), and the demo check fails: the even guess no longer scores 0.4 for the middle category.

</details>

**Bug 3: choosing settings**

```python
dev = [r for year in range(1991, 2006) for r in examples(data, year, lead)]
test = [r for year in range(2006, 2026) for r in examples(data, year, lead)]
candidates = [(scores(test, k, a).mean(), k, a)
              for k in (3, 6, 12, 24) for a in (0, .25, .5, .75, 1)]
value, k, a = min(candidates)
final = scores(test, k, a).mean()
```

Hint: which data picks `k` and `a`?

<details><summary>Answer</summary>

The settings are chosen on the test years and then scored on the same test years. The reported score is then too optimistic. Choose on `dev`, score once on `test`.

</details>

**Bug 4: the interval**

```python
diff = losses[:, 2] - losses[:, 0]          # mix minus climatology, one row per year
rng = np.random.default_rng(42)
draws_mix = rng.integers(0, len(diff), (5000, len(diff)))
draws_clim = rng.integers(0, len(diff), (5000, len(diff)))
boot = losses[draws_mix, 2].mean(1) - losses[draws_clim, 0].mean(1)
interval = np.quantile(boot, [.025, .975])
```

Hint: are the two forecasts still compared on the same years?

<details><summary>Answer</summary>

The mix and climatology are resampled with different year draws, so the comparison is no longer paired. The shared "hard year" noise does not cancel, and the interval becomes much wider. Use one set of draws and resample the paired difference: `diff[draws].mean(1)`.

</details>

## CV bullet points

- Built a leak-checked 3-4 week weather forecast test on NOAA station data (a station proxy for the ECMWF AI Weather Quest, not a leaderboard score): analogue forecast mixed with climatology, settings fixed on 1991-2005, tested on 2006-2025.
- Found that the analogue forecast alone was worse than climatology (RPS 0.8298 vs 0.8271 on six US stations, days 19-25); a 25% mix gave a tiny gain of -0.00076 RPS (95% interval -0.00150 to -0.00006, 5 of 6 stations better), and no clear gain at days 26-32.
- Used paired, year-block bootstrap intervals (whole years resampled jointly across stations) and a test that changes post-issue data to prove no future information leaks; reported the New York null result (+0.0004 RPS, interval includes zero).

## Be ready for these follow-ups

- *"Is this result good?"* Honestly, no: the skill is near zero. It is a small, careful negative-to-neutral result on a proxy. What is good is the test design: fixed settings, paired comparison, year blocks, leak checks.
- *"What was your part?"* Say openly that you worked with an AI assistant. Then explain one decision and its reason, for example: "I resampled whole years, because weeks in one year are related and single-week resampling would make the interval too narrow."
- *"Why not use the real competition data?"* The gridded data and the evaluator need a larger setup. I first wanted a cheap, honest test of the idea. The README says clearly that this is a proxy.
- *"You looked at New York twice. Is that a problem?"* Yes, a small one. The six-station check reuses New York's test years, so it is not fully fresh. The fix is a new reserved period and new stations.

## Where every number comes from

All files are in `results/`. "Six stations" means the six station ids in `panel.json -> hashes`. Lead 19 and 26 are the first days of the ECMWF windows days 19-25 and 26-32 (a week is 7 days in `scripts/weekly.py`).

| Number | Meaning | Source |
|---|---|---|
| 24 | analogue years used | `weekly.json -> 22 -> k` (also `29 -> k`) |
| 25% (0.25) | weight of the analogue forecast in the mix | `weekly.json -> 22 -> mix` (also `29 -> mix`) |
| six / 6 | stations in the panel | count of keys in `panel.json -> hashes` |
| 19, 26 | first day of each forecast window | `panel.json` keys `19`, `26` |
| 25, 32 | last day of each window (first day + 6) | `panel.json` keys `19`, `26` plus the 7-day week in `scripts/weekly.py` |
| three to four weeks / 3-4 week | the time range of days 19-32, as in the README question | `panel.json` keys `19`, `26` plus one week |
| 22, 29 | New York leads in days | `weekly.json` keys `22`, `29` |
| 30 | prior years used for category edges and the pool | setting in `scripts/weekly.py` (`range(year-30, year)`), not a result |
| 1991-2005 | development years | setting in `scripts/weekly.py` (`evaluate`), not a result |
| 20 | number of test years (2006-2025) | setting in `scripts/weekly.py` and `scripts/panel.py` (`range(2006, 2026)`), not a result |
| 2006-2025 | test years | setting in `scripts/weekly.py` and `scripts/panel.py`, not a result |
| 765 | New York development forecasts | `weekly.json -> 22 -> dev_n` |
| 1020 | New York test forecasts | `weekly.json -> 22 -> test_n` |
| 0.8271 | six stations, day 19, climatology RPS | `panel.json -> 19 -> mean[0]` |
| 0.8298 | six stations, day 19, analogues alone | `panel.json -> 19 -> mean[1]` |
| 0.8263 | six stations, day 19, 25% mix | `panel.json -> 19 -> mean[2]` |
| about 0.83 | rough size of the six-station scores | `panel.json -> 19 -> mean` |
| -0.00076 | six stations, day 19, mix minus climatology | `panel.json -> 19 -> delta` |
| -0.00150, -0.00006 | 95% interval of that change | `panel.json -> 19 -> interval` |
| 5 of 6 | stations where the mix was better at day 19 | count of negative values in `panel.json -> 19 -> station_delta` |
| +0.00065 | New York change at day 19 | `panel.json -> 19 -> station_delta -> USW00094728` |
| -0.00115, +0.00035 | 95% interval at day 26 | `panel.json -> 26 -> interval` |
| 0.7976 | New York climatology RPS (both leads) | `weekly.json -> 22 -> climatology` |
| 0.8045 | New York day 22, analogues alone | `weekly.json -> 22 -> raw` |
| +0.0004 | New York mix minus climatology (day 22 and day 29) | `weekly.json -> 22 -> calibrated` minus `climatology` (also `29`) |
| 8 | test years where the mix beat climatology (New York) | `weekly.json -> 22 -> years_better` (also `29`) |
| 0.4 | demo: even 20% guess, middle category happens | `demo.json -> metrics -> uniform` |
| 0.1 | demo: confident correct guess | `demo.json -> metrics -> forecast` |
| 20% | climatology probability for each of five categories | definition (`(1-mix)*.2` in `scripts/weekly.py`), not a result |
| 95% | interval level | `paired95` / `interval` use the 2.5% and 97.5% quantiles in `scripts/weekly.py` and `scripts/panel.py` |
