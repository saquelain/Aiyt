# Learnings

> **2026-12-02: first Short past 1,000 views.** "Pause at exactly 17.17 ⏱ (I bet you can't)" (`stop_timer`, youtube.com/shorts/erRiRU7p8sY) was published 12-02 08:49 UTC and had 1,264 views by that afternoon (the owner saw ~1.7k). It isn't in manifest.jsonl: no session or scheduled run recorded uploading it.

> **2026-12-05 00:20 UTC: 10 Shorts are now past 1,000 views.** Every Day-3 and Day-4 Short that has been public 6h+ passed 1,000: D4-1 11.11 (1,176 at 14h), D4-6 Hinglish 14.14 (1,051 at 10h), D4-2 19.99 (1,036 at 6h). D4-3 5.55 has 517 at 2h.

> **2026-12-05 12:00 UTC: new goal is monetization, and subscribers are the bottleneck.** The channel has **15 subscribers** and ~12k lifetime views. Each Short gets ~1,100–1,700 views but only **0–3 subscribers and 0–1 shares** (`run.py retention` now shows `subs+` and `shares`). YouTube Partner Program: 500 subs + 3M Shorts views in 90 days for the lower tier (fan funding), 1,000 subs + 10M Shorts views in 90 days for ad revenue (reportedly doubling to 20M from 2027-02-01). At ~8k views/day and a few subs/day neither is close. **Judge videos on subs gained, comments and likes per view, not only views**; `run.py plan` now scores views + engagement.

Read this before every run. Add to it after every run.

## Rules (mistakes already made; never repeat them)

1. Cairo's text API can't draw emoji (they become boxes). Put emoji only in titles, or draw them with `canvas.emoji()`.
2. Emoji placed 160px apart at 120px size overlap the operators between them. Leave ≥200px between emoji centres when there's a symbol between them.
3. Similar colours break colour games: ORANGE vs RED and PINK vs PURPLE read the same on a phone. `color_word` uses only RED, BLUE, GREEN, YELLOW, PURPLE.
4. Bumpers placed less than a ball-diameter above a ramp wedge marbles in place for the whole race. Bumpers now sit in the drop holes, and `marble_race` rejects any sim where a marble stops moving (`stuck()`).
5. Obstacles drawn in the same colour as a player (orange bumpers next to an orange marble) confuse viewers. Scenery must use colours no player uses.
6. YouTube's UI covers the bottom ~400px. Countdowns and calls to action belong above y≈1500.
7. `cairo` crashes on a zero scale. Animations that start at size 0 must skip drawing (`emoji()` does).
8. Several `run.py make` running in parallel used to race on `manifest.jsonl`. It now takes a file lock; keep it.
9. Always check that a puzzle's printed answer is correct (emoji_math computes it with `eval` of the same expression it draws). Recheck after any change to the question order.
10. **YouTube caps uploads per channel**, separately from the API quota. On 10-23 the 5th upload failed with `uploadLimitExceeded` after 10 uploads in about 12 hours. Keep batches 24h apart (the daily run does) and never more than 6 in a rolling 24h. Phone-verifying the channel (youtube.com/verify) raises the cap.
11. Scheduled runs read the login from the environment's `YT_TOKEN_JSON` (plus `YT_REFRESH_TOKEN` if the JSON lacks one), not from any session's files. The env had a token with no refresh_token, so **every scheduled run from 10-23 to 12-02 stopped at login**: 40 days with no uploads. If a run hits an auth error, say so loudly to the owner. **It happened again on 12-03/12-04**: the 12-02 session's working login never reached the scheduled environment (YT_TOKEN_JSON still has no refresh_token, YT_REFRESH_TOKEN unset). A working login in one session does not mean the scheduled env is fixed. Also, youtube.com bot-blocks this container (google.com/sorry), so there is no public fallback for stats.
12. Everything visible must stay above y≈1500, including countdown numbers and end text. odd_emoji and emoji_math broke this on day 1 and were moved up on day 2.
13. stop_timer's end box ("Missed it? Try again") and hint line used to sit at y≈1440–1610, below the y=1500 line (Rule 12 broken in the format that wins). On 12-04 they moved to y≤1495. Longer translated strings need a smaller font: Hinglish "Miss ho gaya? Phir try karo" filled the button edge to edge at 64px; it now uses 54px. Check every new language string in the frames PNG.
14. A token generated in an interactive session (`auth.py`) only fixes that session. For scheduled runs it has to be pasted into the environment's `YT_TOKEN_JSON` (or `YT_REFRESH_TOKEN`), and the repo has to be in the task's sources or `git push` gets 403 from the proxy (it did on 12-04).

15. afterimage drew its stare countdown at y=1640, under YouTube's caption (Rule 12 again, in D1-4, D3-5 and D4-5). Found on 12-05 by looking at the frames PNG. The picture is now 900×940 at y=400–1340 and the countdown is at y=1475. **Check every number and label in every format against y=1500, not just the main text.**
16. A new on-screen label overflowed its box: stop_bar's "GREEN ZONE · DAY 1" text (52px) was wider than its 600px pill and got clipped at both ends (caught in the frames PNG on 12-06; pill is now 760px and the text has `max_w=680`). Any text drawn inside a shape needs `max_w` smaller than the shape.

17. A high target at a modest speed makes a long video: 18.99 at 1.7× came out at 15.6s and 22.22 at 2.4× at 13.2s, past the ~13s where retention drops (D3-2: 79%). stop_timer length ≈ target / speed / 0.8 + 1.6s; pick the speed so it's ≤13s **before** making (18.99 needs ≥2.0×, 22.22 ≥2.6×). Read `length_s` in the make output every time.
18. In a new "one frame" pause format, check the frames **next to** the hit frame, not just the hit. stop_slots' first build had slow reels (0.4 cells/frame), so the frame before the jackpot already showed three 7s nearly on the payline, which makes "only one frame" look false. Every reel now moves ≥0.55 cells per frame. Its "JACKPOT!" text also overlapped the machine's frame (moved to y=1460).

## Baseline (before this pipeline)

- 6 public Shorts from 2026-10-21/22 (escape-the-rings physics sims, one odd-one-out) had **1–5 views each** after a day. Older narrated "What If"/history videos got 0–14 views. Older Valorant clips got 400–2,000 views, so real, watchable moments beat slideshows. Those older videos are private.

## Experiments

Day 1 tests six formats at once, one each, at different times, to find a direction fast.

| exp | format | publish (UTC) | title | views @24h | views @48h | notes |
|---|---|---|---|---|---|---|
| D1-1 | marble_race | 10-22 20:50 | Marble race: comment your color 👇 | 4 (at 40 days) | | 20s, 13 lead changes |
| D1-2 | emoji_math | 10-22 22:30 | Most people get this WRONG 😳 | 5 (at 40 days) | | answer 45 (3+7×6) |
| D1-3 | odd_emoji | 10-23 00:30 | Can you find the different emoji? 🔍 | 3 (at 40 days) | | 3 levels, 22s |
| D1-4 | afterimage | 10-23 02:30 | Stare at the dot for 15 seconds… 🤯 | 14 (at 40 days) | | Indian flag |
| D1-5 | stop_timer | 10-23 04:30 | Pause at exactly 7.16 ⏱️ (I bet you can't) | 15 (at 40 days) | | 9s, loops |
| D1-6 | color_word | 10-23 06:30 | Only 1% can finish this brain test 😵 | 1 (at 40 days) | | 16 words |
| D2-3 | stop_timer | 10-23 09:30 | Stop the timer at 10.30 😤 | 26 (at 40 days) | | faster: speed 1.5 |
| D2-6 | color_word | 10-23 12:00 | Your brain will glitch at the end 🧠 | 5 (at 40 days) | | shorter: 12 words, 15s |
| D2-2 | emoji_math | 10-23 14:00 | Sirf 1% log solve kar paate hain 🧠 | 0 (at 40 days) | | NEW: Hinglish, India prime time |
| D2-4 | odd_emoji | 10-23 16:00 | Alag emoji dhundo 👀 Level 3 impossible hai | 1 (at 40 days) | | NEW: Hinglish, India prime time |
| X-1717 | stop_timer | 12-02 08:49 | Pause at exactly 17.17 ⏱️ (I bet you can't) | 1,252+ | 1,351 | **winner**; uploaded outside the pipeline |
| D3-1 | stop_timer | 12-02 19:30 | Pause at exactly 13.13 ⏱️ (I bet you can't) | 1,192 (37h) | 1,406 (45h) | repeating-digit target, winning title |
| D3-5 | afterimage | 12-02 22:30 | Your brain will see colors that aren't there 😳 | 1,216 (34h) | 1,219 (42h) | explore: Japan flag |
| D3-2 | stop_timer | 12-03 01:30 | Pause at exactly 21.21 ⏱️ (I bet you can't) | 1,230 (31h) | 1,230 (39h) | repeating digits, faster (2.2×) |
| D3-4 | stop_timer | 12-03 04:30 | Only 1 in 1000 can stop at 9.25 ⏱️ | 1,341 (28h) | 1,341 (36h) | title test: different hook, random target |
| D3-3 | stop_timer | 12-03 07:30 | Pause at exactly 9.99 ⏱️ (I bet you can't) | 1,557 (25h) | 1,557 (33h) | x.99 target, slower (1.3×) |
| D4-1 | stop_timer | 12-04 10:30 | Pause at exactly 11.11 ⏱️ (I bet you can't) | 1,446 (22h) | 2,227 (46h) | repeating digits, 1.4×; 850 views at 6h, 1,176 at 14h; 1,867 at 30h, 2,213 at 38h, still growing |
| D4-6 | stop_timer | 12-04 14:30 | Exactly 14.14 pe rok ke dikhao ⏱️ (99% fail) | 1,054 (26h) | 1,338 (50h) | explore: Hinglish on-screen + title, India prime time; **527 views at 1.8h**, the fastest start yet; 1,051 at 10h; flat (1,052) at 34h, then a late jump to 1,338 at 50h |
| D4-2 | stop_timer | 12-04 18:30 | Only 1 in 1000 can stop at 19.99 ⏱️ | 2,491 (22h) | 3,506 (46h) | **channel best**, x.99 + "1 in 1000" title (the two best D3 ideas), 2.0×; 1,036 at 6h; **3,406 views / 100 likes at 30h**, still growing |
| D4-3 | stop_timer | 12-04 22:30 | Pause at exactly 5.55 ⏱️ (I bet you can't) | 1,786 (26h) | 1,955 (42h) | slow 0.9×, short (8.9s); 517 at 1.9h; 1,294 at 18h |
| D4-5 | afterimage | 12-05 02:30 | Your brain will see colors that aren't there 😳 | 1,285 (22h) | 1,309 (38h) | explore: rainbow scene, D3-5's title; 1,167 at 14h; 1,285 at 22h |
| D4-4 | stop_timer | 12-05 06:30 | Try to pause at 12.34 👀 | 1,227 (26h) | 1,238 (34h) | title test: softer hook, sequential digits; 771 at 1.8h; 1,185 at 10h; 1,212 at 18h |
| D5-1 | stop_timer | 12-05 11:00 | Pause at exactly 7.77 ⏱️ (I bet you can't) | 1,487 (21h) | 1,868 (45h) | repeating digits, slow 1.1×, 10.0s; 1,122 at 5h (fastest start yet); 1,409 at 13h |
| D5-2 | stop_timer | 12-05 14:00 | 16.16 pe pause karo 😤 sirf 1% kar paate hain | 998 (26h) | 997 (42h) | 2nd Hinglish, 2nd Hinglish title, India prime time; 743 at 2.4h; 992 at 10h |
| D5-6 | stop_bar | 12-05 17:00 | Pause when the line is in the GREEN ⏱️ (level 3 is impossible) | **4,048 (23h)** | **7,488 (39h)** | **NEW format**: needle sweeps a bar 3× faster each level, one frame in the green per level; 7.8s; **1,457 views at 7h** (198 v/h); **2,278 at 15h**; **4,048 at 23h, channel best**; 6,717 at 31h, 7,488 at 39h (still +96 v/h); only 26 likes (0.35%) |
| D5-3 | stop_timer | 12-05 20:00 | Only 1 in 1000 can stop at 15.99 ⏱️ | 1,620 (28h) | 1,685 (36h) | x.99 + "1 in 1000", 1.8× (kept ≤12.3s since 13s+ lost retention); **1,131 at 4h** (260 v/h, fastest start ever); 1,227 at 12h; 1,382 at 20h |
| D5-5 | afterimage | 12-06 00:00 | Your brain will see colors that aren't there 😳 | 1,458 (24h) | 1,495 (32h) | Brazil flag; countdown moved above y=1500 (Rule 15); 1,197 at 8h; 1,378 at 16h |
| D5-4 | stop_timer | 12-06 04:00 | Pause at exactly 3.33 ⏱️ (looks easy, it isn't) | 1,238 (28h) | | very slow 0.5×; new title ending; 873 at 4h; 1,196 at 12h; 1,228 at 20h |
| D6-4 | stop_timer | 12-06 11:00 | Pause at exactly 2.22 ⏱️ (looks easy, it isn't) | | | slowest yet 0.4×, 8.5s; repeats D5-4's title ending; **1,287 at 5h** (240 v/h, fastest stop_timer start); 1,324 at 13h (slowed); 1,349 at 21h |
| D6-2 | stop_bar | 12-06 14:00 | Green zone challenge · Day 1: 4 levels, can you beat the last one? ⏱️ | | | **NEW series** for subs: "GREEN ZONE · DAY 1" badge, 4 levels (2.4/1.5/0.9/0.6s), end card "follow for day 2"; 9.0s; 948 at 2.4h (403 v/h); 1,336 at 10h; 1,343 at 18h (flat since 10h) |
| D6-1 | stop_timer | 12-06 17:00 | Only 1 in 1000 can stop at 12.99 ⏱️ | | | "1 in 1000" + x.99 (3rd time), 1.6×, 11.8s; 1,106 / 27 likes at 7h; 1,213 at 15h |
| D6-5 | stop_bar | 12-06 20:00 | Only 1 in 1000 can stop it in the green 👀 | | | 2nd stop_bar, "1 in 1000" title, sweeps 2.2/1.3/0.8, 7.5s; **1,126 at 4.4h** (259 v/h); 1,234 at 12h (slowed) |
| D6-6 | stop_timer | 12-06 23:00 | Pause at exactly 10.01 ⏱️ (I bet you can't) | | | palindrome target, 1.3×, 11.2s; 196 at 1.4h; 1,138 at 9h |
| D6-3 | stop_timer | 12-07 03:00 | Only 1 in 1000 can stop at 8.88 ⏱️ | | | repeating digits + "1 in 1000", 1.2×, 10.8s; 803 / 21 likes at 5h |
| D7-4 | stop_bar | 12-07 11:00 | Pause when the line is in the GREEN ⏱️ (level 3 is impossible) | | | D5-6's exact title (the 7.5k Short) on a new seed, sweeps 2.3/1.4/0.85, 7.8s: does the title carry it? |
| D7-2 | stop_bar | 12-07 14:00 | Green zone challenge · Day 2: 4 levels, can you beat the last one? ⏱️ | | | series Day 2, same slot as Day 1, sweeps 2.2/1.4/0.85/0.55, 8.6s, end card "follow for day 3" |
| D7-6 | stop_slots | 12-07 17:00 | Pause on 7 7 7 🎰 (only one frame has it) | | | **NEW format**: 3-reel slot machine, one frame shows 777 (payline turns green, "JACKPOT!"), 8.8s |
| D7-1 | stop_timer | 12-07 20:00 | Only 1 in 1000 can stop at 18.99 ⏱️ | | | "1 in 1000" + x.99 (4th time), 2.1×, 11.5s |
| D7-5 | stop_timer | 12-07 23:00 | Pause at exactly 7.07 ⏱️ (I bet you can't) | | | palindrome-ish target, 1.0×, 10.4s |
| D7-3 | stop_timer | 12-08 03:00 | Pause at exactly 22.22 ⏱️ (I bet you can't) | | | highest target yet, fast 2.8×, 12.9s |

## What the data says so far

- 10-23 07:40 UTC (videos 1–11h old): D1-1 marble_race 3 views, all other day-1 Shorts 0. Too early to judge. Note: brand-new Shorts on this channel are getting almost no first-hour impressions, so distribution is the bottleneck, not just the format.

- 12-02 (public RSS feed, the API login was broken): all three `stop_timer` Shorts are the channel's top three: 17.17 → 1,264, 10.30 (D2-3) → 26, 7.16 (D1-5) → 15. Next best: afterimage 14. Everything else is 0–7. **stop_timer is the winning format**: about 9s, loops, a clear challenge, comment bait ("I got it!"). Give it most slots, varying target, speed, colours and title, and keep 1–2 slots for exploring.

- 12-02 18:00 UTC via API: 17.17 Short 1,252 views / 22 likes. Every other format stayed at 0–14 after 40 days, so those formats get almost no distribution here. Plan from now on: **4 of 6 daily slots go to stop_timer variations** (target style: repeating digits like 13.13 vs x.99 vs random; speed; colour; title wording), with 1–2 exploration slots. Day 3 tests whether repeating-digit targets plus the exact winning title wording reproduce the hit.

- 12-04 09:00 UTC via API: **all 6 Day-3 Shorts passed 1,000 views within 25–37h** (1,192–1,557), and 17.17 is at 1,351. The channel now gets real distribution for new Shorts, which it didn't in October. The afterimage (Japan, new title) also reached 1,216, so the format isn't the only thing that matters. "Your brain will see colors…" gets views where "Stare at the dot…" got 14 in October, but the channel-level change makes that comparison weak. Per hour, the best were 9.99 (x.99 target, slow 1.3×, 61 v/h) and "Only 1 in 1000 can stop at 9.25" (47 v/h). Repeating digits (13.13, 21.21) did fine but not better. Day 4: 4 English stop_timer (11.11, 19.99 + "1 in 1000", slow 5.55, "Try to pause at 12.34"), plus 2 exploration slots: the first Hinglish stop_timer, and an afterimage with the rainbow scene. Retention is unavailable: the Analytics API returns 403 even with the new token, which has the yt-analytics scope, so the YouTube Analytics API is probably not enabled in the Google Cloud project.

- 12-04 16:20 UTC via API (the scheduled env's login worked this time): **views stop growing after about a day.** D3-3 (1,557), D3-2 (1,230), D3-4 (1,341) and D3-5 (1,219) didn't move between ~25–37h and ~33–45h; only D3-1 still grew (1,192 → 1,406). So the first 24h decides a Short's total, and the 24h number is a fair score. Day 4 starts much faster than Day 3: D4-1 (11.11) hit 850 in 6h, and **the first Hinglish stop_timer (D4-6, 14.14) hit 527 in under 2h**, the fastest start on the channel. If that holds at 24h, Hinglish stop_timer earns a regular slot. The October Shorts got a small trickle (D1-5 15 → 25, D2-4 1 → 19). Retention is still unavailable ("no analytics yet").

- 12-05 00:20 UTC via API: **retention works now** (`run.py retention`). stop_timer is watched 80–96% of its 9–13s length (D3-1 13.13: 96%, D3-4: 90%, D3-2 at 13.2s and 2.2× speed: 80%, so the longer/faster one holds people less). X-1717 averages 19s on a ~9s clip, i.e. people loop it. The afterimage D3-5 holds 90% of 23.8s, much better than October's "Stare at the dot" (49%). **YouTube revised some counts down**: D3-3 9.99 went 1,557 → 1,216 and D3-4 1,341 → 1,313 (spam/bot view filtering), so D3-3 is no longer the clear per-hour leader; treat counts within ~10–20% as ties. Day 4 is starting faster than Day 3 (all three judged-age ones passed 1,000 in 6–14h; D4-3 has 517 at 2h), so the channel's distribution is still rising. No Day-4 video is 24h old yet.

- 12-05 08:20 UTC via API: **10 Shorts past 1,000; every Short since 12-02 has passed or is about to pass 1k** (D4-5 afterimage 961 at 6h, D4-4 771 at 2h). Judged-age numbers: D4-1 11.11 1,446 at 22h, the best 24h score so far. D4-2 19.99 "1 in 1000" has 1,344 at 14h and **39 likes, the most of any Short**: that title plus x.99 keeps winning on engagement. Hinglish D4-6 started fastest (527 at 2h) but went flat at 1,051–1,053 from 10h to 18h, so it lands in the same ~1.0–1.4k band as English, not above it. The pattern: almost every new Short lands at ~1.0–1.5k and then stops, whatever the target, speed or title. That looks like a channel-level distribution ceiling per Short rather than a format ceiling. Breaking it probably needs something that gets more rewatches/shares, not small stop_timer tweaks. So today adds a new format (`stop_bar`, three levels for rewatching) and keeps 4 stop_timer slots. Retention: D4 has no analytics yet. `run.py plan` gave 6× stop_timer; overridden to 4 + afterimage (2 for 2 at 1k+ when public 24h) + 1 new.

- 12-05 11:45 UTC via API: **the ~1.4k ceiling broke twice**: D4-2 "Only 1 in 1000 can stop at 19.99" 1,743 views / 57 likes at 17h (by far the most likes per view, 3.3%), D4-1 11.11 1,647 at 25h and still growing. Hinglish D4-6 flat at ~1,054 since 10h; afterimage rainbow D4-5 stuck at 961. **Subscribers per video (Analytics, lagged): 0–3**, the real problem for monetization. Changes made today: stop_timer's end card now asks "COMMENT YOUR TIME" and says "new challenge every day · follow" (Hinglish too), lasting 1.6s instead of 1.2s; every upload description says a new challenge comes daily and asks to follow; `plan` scores views + engagement. Next: test series titles that give a reason to follow (e.g. "Day 6: …", "Level 7: …"), build toward a recognisable daily challenge, and give big new ideas the explore slots rather than title tweaks.

- 12-05 16:20 UTC via API: **D4-2 "Only 1 in 1000 can stop at 19.99" is the channel's best Short: 2,491 views and 86 likes (3.5%) at 22h**, and D4-1 11.11 is still growing at 30h (1,867). Both broke the ~1.4k band, so the ceiling isn't fixed: the "1 in 1000" + x.99 combo now leads on both views and likes. Hinglish D4-6 is flat at 1,054 since 10h (lowest of Day 4); English still wins. Day-5 starts are the fastest yet (D5-1 7.77: 1,122 at 5h). Channel: **16 subscribers** (+1 since 12:00), 22.6k lifetime views. Retention for D4/D5: no analytics yet.

- 12-06 00:20 UTC via API: **D4-2 "Only 1 in 1000 can stop at 19.99" reached 3,406 views and 100 likes (2.9%) at 30h and is still climbing**; D4-1 11.11 is at 2,213 at 38h, also still growing. So the best Shorts no longer stop at ~24h; the "views stop after a day" rule from 12-04 only holds for average ones. D4-3 5.55 scored 1,786 at 26h (3rd best 24h score). **The new `stop_bar` format (D5-6) got 1,457 views in 7h (198 v/h)**, faster than any stop_timer at that age except D5-3; it deserves 1–2 slots tomorrow (as a numbered series, per the ideas queue). D5-3 "Only 1 in 1000 can stop at 15.99" has the fastest start ever (1,131 at 4h): "1 in 1000" + x.99 is now 2 for 2 as top performers. Hinglish stays at the bottom of the stop_timer pack (D4-6 flat at 1,052; D5-2 992 at 10h vs ~1,400 for English at the same age). Afterimage is steady at ~1.2–1.3k. **Subscribers: 15** (the API shows 15, not 16), 22.6k lifetime views: views keep rising but subs don't, so subscriber conversion is still the problem to work on.

- 12-06 08:20 UTC via API: **`stop_bar` (D5-6) has 2,278 views at 15h (148 v/h), the second-best Short ever at that age**; one new format went straight to the top tier, so it gets 2 slots today. D4-2 "1 in 1000 / 19.99" keeps climbing (3,486 / 101 likes at 38h); D4-1 11.11 2,227 at 46h; D4-3 5.55 1,938 at 34h. Judged-age floor is still ~1.2k (D4-4 12.34 1,227; afterimage rainbow 1,300). Hinglish D5-2 996 at 18h confirms Hinglish trails English by ~30%: no Hinglish today. D5-4 3.33 (0.5×, "looks easy, it isn't") had 873 at 4h, a strong start, so very slow targets get another try (2.22). **Subscribers: 16** (+1 in a day) with 29.9k lifetime views; subs per Short are still 0–3 (analytics lag: D4/D5 show "no analytics yet"). Today's answer to the sub problem: the first numbered series ("Green zone · Day 1", 4 levels, end card "follow for day 2"). If it converts better, continue it daily (Day 2, 3, …) with a new level each day. Uploads went out 23h20m after the previous batch without hitting `uploadLimitExceeded`, so 12 uploads in ~23.3h was tolerated (Rule 10's limit is about bursts within ~12h).

- 12-06 16:20 UTC via API: **`stop_bar` D5-6 is now the channel's best Short: 4,048 views at 23h** (vs D4-2's 2,491 at 22h), but only 24 likes (0.6%, vs D4-2's 2.9%): it spreads further but people engage less, so watch its subs+ when analytics arrive. The second stop_bar (D6-2, "Green zone · Day 1" series) has 948 views in 2.4h (403 v/h), the fastest start ever, and D6-4 2.22 (0.4×) has 1,287 at 5h, the fastest stop_timer start: very slow targets and stop_bar both start hot. stop_bar is 2 for 2; give it more slots tomorrow. Hinglish D4-6 jumped from 1,052 (flat 10–42h) to 1,338 at 50h, so even "flat" Shorts can get a late second push. **Subscribers: 18** (+2 since this morning, the best day yet), 35.4k lifetime views.

- 12-07 00:20 UTC via API: **`stop_bar` D5-6 has 6,717 views at 31h (4,048 at 23h → +2,669 in 8h), about 2× the next-best Short ever (D4-2 3,499) and still accelerating.** Likes stay low (25, 0.4%), so it's getting reach, not engagement; subs+ still unknown (no analytics yet for D5/D6). stop_bar is 3 for 3: D6-5 ("1 in 1000 … green") has 1,126 at 4.4h, the fastest stop_bar start, while the "Green zone · Day 1" series (D6-2) slowed to 1,336 at 10h. Judged at 24h+: D5-3 "1 in 1000 / 15.99" 1,620 (28h, 40 likes = 2.5%, keeps the like-rate lead for that title), D5-5 Brazil afterimage 1,458 (24h, best afterimage), D5-2 Hinglish 995 (34h, still the floor). Very slow targets start fast but stop early (D6-4 2.22: 1,287 at 5h, 1,324 at 13h; D5-4 3.33: 1,228 at 20h). **Subscribers: 18**, unchanged since 12-06 16:20.

- 12-07 08:20 UTC via API (daily run): **`stop_bar` D5-6 is at 7,488 views at 39h, still adding ~96 v/h**, over 2× any other Short; but likes stay tiny (26, 0.35%), so it travels without engaging. The other two stop_bar Shorts are ordinary (D6-2 series Day 1 1,343 at 18h, flat since 10h; D6-5 1,234 at 12h), so D5-6 is partly a lucky push, not proof that every stop_bar breaks out. Today tests that directly: D7-4 reuses D5-6's exact title on a new seed. stop_timer judged at 24h+ sits at 1.2–1.9k (D5-1 7.77 1,868; D5-3 "1 in 1000 / 15.99" 1,685 with 41 likes = 2.4%, still the best like rate; D5-4 3.33 1,238). Hinglish D5-2 997, still the floor. **Subscribers gained (Analytics, lagged to D3/D4): D3-2 3, D3-3 2, D3-5 afterimage 2, D4-2 1, D4-4 1, the rest 0**; that's ~9 subs from ~16k views (≈0.06%). D5/D6 analytics not in yet, so whether the "follow" end card or the series helps is still unknown. **Subscribers: 18** (unchanged for ~16h). `plan` asked for 6× stop_bar (one judged video, 7.5k); overridden to 3 stop_timer + 2 stop_bar (series Day 2 + D5-6's title) + 1 new format (`stop_slots`, pause on 777).

## Ideas queue (try when a slot frees up)

- **Series for subscribers**: a numbered daily challenge ("Day 6 of the pause challenge", "Level 7") so a viewer has a reason to follow; stop_bar's levels fit this.
- Seamless loops (end frame flows straight into the first) under 8s, to push average watched above 100%.

- Hindi/Hinglish versions of the best-performing format (big audience, less competition).
- "Which one are you?" / "pick a box" choice videos (comment bait without being misleading).
- Ball battle sims ("which color survives"), satisfying loops under 10s (rewatch rate).
- Countdown "guess the emoji movie/song" quizzes.
- Same winning format with three different title hooks to test titles alone.
