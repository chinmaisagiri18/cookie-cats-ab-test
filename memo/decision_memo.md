# Decision memo: keep the first gate at level 30

**Decision:** Keep the gate at level 30. Do not roll out level 40.
**Owner:** product analytics (portfolio exercise on public data)

**Why.** Moving the gate to level 40 lowered 7-day retention by 0.82 percentage points
(19.0% to 18.2%). The 95% CI runs from 0.31 to
1.33 points lower. The chance that level 40 is actually better is
0.08%. On a base of 1 million new players a month, that is roughly
8,201 fewer players still active after a week.

**What did not change.** 1-day retention and rounds played were statistically flat, so the cost shows up later, not in
the first session. One reading is that the earlier gate pause makes players take a break and come back, which helps them stick.

**Caveat to clear first.** The traffic split was 49.6% / 50.4%
instead of 50/50 (p = 0.009). A worst-case adjustment for the missing players still favours level 30,
but the assignment logs should be checked before the next test.

**Next test.** Try a gate at level 25, with the split monitored daily and 7-day retention as the pre-registered primary metric.
