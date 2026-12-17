# Phase 6.3 - BO3 Matchup Evaluation: Final Verification Report

- Generated: 2026-12-13T13:58:04+0100
- Phase: 6.3  (smoke=False, workers=4)

## Configuration

- Decks (12): 1 Red-Yellow, 2 Green-Red, 4 Blue-Red, 6 Yellow, 7 Green-Yellow, 8 Blue, 9 Green-Red-Yellow, 10 Green, 11 Blue-Green-Red, 13 Blue-Red-Yellow, 16 Red, 19 Blue-Green-2
- Pairings: 66   Matches/pairing: 30   Reps/orientation: 15
- Agent: greedy    Sideboard: NoSideboard    Reveal-after-game-1: True    Fmt: bo3
- Seed formula: `pairing_index * 100000 + orientation * 1000 + repetition (repetition 0..14)`
- Wilson z = 1.96
- Denominator policy: Wilson on decisive (wins+losses); draw rate on completed; incomplete on planned
- Retry policy: max 1 retry per match with same seed
- Measured serial throughput: 1.353 s/game (12-game benchmark, greedy, this machine) - 4-worker scaling is an unverified projection.

## Schedule / Seating audit
- Planned: 1980  (unique seeds 1980, collisions 0)
- Seat balance: min 165 / max 165 per (deck, seat)
- Starter balance: min 154 / max 176 per deck (Game 1)

## Integrity (planned is invariant)

| metric | value |
|---|---|
| planned | 1980 |
| completed | 1080 |
| incomplete | 900 |
| decisive | 1080 |
| drawn | 0 |
| retried | 900 |
| completed + incomplete | 1980 (must equal planned) |
| incomplete counted as W/L/D | 0 (must be 0) |

## Execution
- Wall time: 986.0 s   (match time 985.9 s)
- Retried matches: 900
- Incomplete matches: 900
  - seed 400000 (1 vs 8, o=0): ValueError: unknown card 'Delamain: Rideshare AI'
  - seed 401001 (1 vs 8, o=1): ValueError: unknown card 'Delamain: Rideshare AI'
  - seed 400002 (1 vs 8, o=0): ValueError: unknown card 'Delamain: Rideshare AI'
  - seed 401003 (1 vs 8, o=1): ValueError: unknown card 'Delamain: Rideshare AI'
  - seed 400004 (1 vs 8, o=0): ValueError: unknown card 'Delamain: Rideshare AI'
  - seed 401005 (1 vs 8, o=1): ValueError: unknown card 'Delamain: Rideshare AI'
  - seed 400006 (1 vs 8, o=0): ValueError: unknown card 'Delamain: Rideshare AI'
  - seed 401007 (1 vs 8, o=1): ValueError: unknown card 'Delamain: Rideshare AI'
  - seed 400008 (1 vs 8, o=0): ValueError: unknown card 'Delamain: Rideshare AI'
  - seed 401009 (1 vs 8, o=1): ValueError: unknown card 'Delamain: Rideshare AI'
  - seed 400010 (1 vs 8, o=0): ValueError: unknown card 'Delamain: Rideshare AI'
  - seed 401011 (1 vs 8, o=1): ValueError: unknown card 'Delamain: Rideshare AI'
  - seed 400012 (1 vs 8, o=0): ValueError: unknown card 'Delamain: Rideshare AI'
  - seed 401013 (1 vs 8, o=1): ValueError: unknown card 'Delamain: Rideshare AI'
  - seed 400014 (1 vs 8, o=0): ValueError: unknown card 'Delamain: Rideshare AI'
  - seed 401015 (1 vs 8, o=1): ValueError: unknown card 'Delamain: Rideshare AI'
  - seed 400016 (1 vs 8, o=0): ValueError: unknown card 'Delamain: Rideshare AI'
  - seed 401017 (1 vs 8, o=1): ValueError: unknown card 'Delamain: Rideshare AI'
  - seed 400018 (1 vs 8, o=0): ValueError: unknown card 'Delamain: Rideshare AI'
  - seed 401019 (1 vs 8, o=1): ValueError: unknown card 'Delamain: Rideshare AI'

## Pooled per-matchup results (Wilson 95% CIs, decisive denominator)

> Wilson CIs estimate the *win probability conditional on a decisive match*, per matchup. They assume an i.i.d. binomial model. Distinct deterministic seeds provide distinct pseudorandom streams but do **not** establish statistical independence - treat these as descriptive estimates, not confidence statements about independent trials.

| A | B | A name | B name | planned | completed | decisive | W-A | W-B | drawn | incomplete | A win% | A 95% CI | B win% | B 95% CI | draw% |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 2 | Red-Yellow | Green-Red | 30 | 30 | 30 | 1 | 29 | 0 | 0 | 3.3% [-4.7%, 11.4%] | 96.7% [88.6%, 104.7%] | 0.0% |
| 1 | 4 | Red-Yellow | Blue-Red | 30 | 30 | 30 | 6 | 24 | 0 | 0 | 20.0% [6.1%, 33.9%] | 80.0% [66.1%, 93.9%] | 0.0% |
| 1 | 6 | Red-Yellow | Yellow | 30 | 30 | 30 | 7 | 23 | 0 | 0 | 23.3% [8.8%, 37.9%] | 76.7% [62.1%, 91.2%] | 0.0% |
| 1 | 7 | Red-Yellow | Green-Yellow | 30 | 30 | 30 | 9 | 21 | 0 | 0 | 30.0% [14.4%, 45.6%] | 70.0% [54.4%, 85.6%] | 0.0% |
| 1 | 8 | Red-Yellow | Blue | 30 | 0 | 0 | 0 | 0 | 0 | 30 | n/a | n/a | n/a |
| 1 | 9 | Red-Yellow | Green-Red-Yellow | 30 | 30 | 30 | 14 | 16 | 0 | 0 | 46.7% [29.9%, 63.5%] | 53.3% [36.5%, 70.1%] | 0.0% |
| 1 | 10 | Red-Yellow | Green | 30 | 30 | 30 | 4 | 26 | 0 | 0 | 13.3% [1.1%, 25.5%] | 86.7% [74.5%, 98.9%] | 0.0% |
| 1 | 11 | Red-Yellow | Blue-Green-Red | 30 | 30 | 30 | 2 | 28 | 0 | 0 | 6.7% [-3.1%, 16.4%] | 93.3% [83.6%, 103.1%] | 0.0% |
| 1 | 13 | Red-Yellow | Blue-Red-Yellow | 30 | 30 | 30 | 4 | 26 | 0 | 0 | 13.3% [1.1%, 25.5%] | 86.7% [74.5%, 98.9%] | 0.0% |
| 1 | 16 | Red-Yellow | Red | 30 | 0 | 0 | 0 | 0 | 0 | 30 | n/a | n/a | n/a |
| 1 | 19 | Red-Yellow | Blue-Green-2 | 30 | 0 | 0 | 0 | 0 | 0 | 30 | n/a | n/a | n/a |
| 2 | 4 | Green-Red | Blue-Red | 30 | 30 | 30 | 25 | 5 | 0 | 0 | 83.3% [70.2%, 96.4%] | 16.7% [3.6%, 29.8%] | 0.0% |
| 2 | 6 | Green-Red | Yellow | 30 | 30 | 30 | 24 | 6 | 0 | 0 | 80.0% [66.1%, 93.9%] | 20.0% [6.1%, 33.9%] | 0.0% |
| 2 | 7 | Green-Red | Green-Yellow | 30 | 30 | 30 | 30 | 0 | 0 | 0 | 100.0% [94.3%, 105.7%] | 0.0% [-5.7%, 5.7%] | 0.0% |
| 2 | 8 | Green-Red | Blue | 30 | 0 | 0 | 0 | 0 | 0 | 30 | n/a | n/a | n/a |
| 2 | 9 | Green-Red | Green-Red-Yellow | 30 | 30 | 30 | 28 | 2 | 0 | 0 | 93.3% [83.6%, 103.1%] | 6.7% [-3.1%, 16.4%] | 0.0% |
| 2 | 10 | Green-Red | Green | 30 | 30 | 30 | 26 | 4 | 0 | 0 | 86.7% [74.5%, 98.9%] | 13.3% [1.1%, 25.5%] | 0.0% |
| 2 | 11 | Green-Red | Blue-Green-Red | 30 | 30 | 30 | 24 | 6 | 0 | 0 | 80.0% [66.1%, 93.9%] | 20.0% [6.1%, 33.9%] | 0.0% |
| 2 | 13 | Green-Red | Blue-Red-Yellow | 30 | 30 | 30 | 29 | 1 | 0 | 0 | 96.7% [88.6%, 104.7%] | 3.3% [-4.7%, 11.4%] | 0.0% |
| 2 | 16 | Green-Red | Red | 30 | 0 | 0 | 0 | 0 | 0 | 30 | n/a | n/a | n/a |
| 2 | 19 | Green-Red | Blue-Green-2 | 30 | 0 | 0 | 0 | 0 | 0 | 30 | n/a | n/a | n/a |
| 4 | 6 | Blue-Red | Yellow | 30 | 30 | 30 | 15 | 15 | 0 | 0 | 50.0% [33.2%, 66.8%] | 50.0% [33.2%, 66.8%] | 0.0% |
| 4 | 7 | Blue-Red | Green-Yellow | 30 | 30 | 30 | 18 | 12 | 0 | 0 | 60.0% [43.5%, 76.5%] | 40.0% [23.5%, 56.5%] | 0.0% |
| 4 | 8 | Blue-Red | Blue | 30 | 0 | 0 | 0 | 0 | 0 | 30 | n/a | n/a | n/a |
| 4 | 9 | Blue-Red | Green-Red-Yellow | 30 | 30 | 30 | 14 | 16 | 0 | 0 | 46.7% [29.9%, 63.5%] | 53.3% [36.5%, 70.1%] | 0.0% |
| 4 | 10 | Blue-Red | Green | 30 | 30 | 30 | 9 | 21 | 0 | 0 | 30.0% [14.4%, 45.6%] | 70.0% [54.4%, 85.6%] | 0.0% |
| 4 | 11 | Blue-Red | Blue-Green-Red | 30 | 30 | 30 | 2 | 28 | 0 | 0 | 6.7% [-3.1%, 16.4%] | 93.3% [83.6%, 103.1%] | 0.0% |
| 4 | 13 | Blue-Red | Blue-Red-Yellow | 30 | 30 | 30 | 12 | 18 | 0 | 0 | 40.0% [23.5%, 56.5%] | 60.0% [43.5%, 76.5%] | 0.0% |
| 4 | 16 | Blue-Red | Red | 30 | 0 | 0 | 0 | 0 | 0 | 30 | n/a | n/a | n/a |
| 4 | 19 | Blue-Red | Blue-Green-2 | 30 | 0 | 0 | 0 | 0 | 0 | 30 | n/a | n/a | n/a |
| 6 | 7 | Yellow | Green-Yellow | 30 | 30 | 30 | 18 | 12 | 0 | 0 | 60.0% [43.5%, 76.5%] | 40.0% [23.5%, 56.5%] | 0.0% |
| 6 | 8 | Yellow | Blue | 30 | 0 | 0 | 0 | 0 | 0 | 30 | n/a | n/a | n/a |
| 6 | 9 | Yellow | Green-Red-Yellow | 30 | 30 | 30 | 12 | 18 | 0 | 0 | 40.0% [23.5%, 56.5%] | 60.0% [43.5%, 76.5%] | 0.0% |
| 6 | 10 | Yellow | Green | 30 | 30 | 30 | 3 | 27 | 0 | 0 | 10.0% [-1.1%, 21.1%] | 90.0% [78.9%, 101.1%] | 0.0% |
| 6 | 11 | Yellow | Blue-Green-Red | 30 | 30 | 30 | 5 | 25 | 0 | 0 | 16.7% [3.6%, 29.8%] | 83.3% [70.2%, 96.4%] | 0.0% |
| 6 | 13 | Yellow | Blue-Red-Yellow | 30 | 30 | 30 | 13 | 17 | 0 | 0 | 43.3% [26.6%, 60.0%] | 56.7% [40.0%, 73.4%] | 0.0% |
| 6 | 16 | Yellow | Red | 30 | 0 | 0 | 0 | 0 | 0 | 30 | n/a | n/a | n/a |
| 6 | 19 | Yellow | Blue-Green-2 | 30 | 0 | 0 | 0 | 0 | 0 | 30 | n/a | n/a | n/a |
| 7 | 8 | Green-Yellow | Blue | 30 | 0 | 0 | 0 | 0 | 0 | 30 | n/a | n/a | n/a |
| 7 | 9 | Green-Yellow | Green-Red-Yellow | 30 | 30 | 30 | 12 | 18 | 0 | 0 | 40.0% [23.5%, 56.5%] | 60.0% [43.5%, 76.5%] | 0.0% |
| 7 | 10 | Green-Yellow | Green | 30 | 30 | 30 | 8 | 22 | 0 | 0 | 26.7% [11.5%, 41.8%] | 73.3% [58.2%, 88.5%] | 0.0% |
| 7 | 11 | Green-Yellow | Blue-Green-Red | 30 | 30 | 30 | 1 | 29 | 0 | 0 | 3.3% [-4.7%, 11.4%] | 96.7% [88.6%, 104.7%] | 0.0% |
| 7 | 13 | Green-Yellow | Blue-Red-Yellow | 30 | 30 | 30 | 5 | 25 | 0 | 0 | 16.7% [3.6%, 29.8%] | 83.3% [70.2%, 96.4%] | 0.0% |
| 7 | 16 | Green-Yellow | Red | 30 | 0 | 0 | 0 | 0 | 0 | 30 | n/a | n/a | n/a |
| 7 | 19 | Green-Yellow | Blue-Green-2 | 30 | 0 | 0 | 0 | 0 | 0 | 30 | n/a | n/a | n/a |
| 8 | 9 | Blue | Green-Red-Yellow | 30 | 0 | 0 | 0 | 0 | 0 | 30 | n/a | n/a | n/a |
| 8 | 10 | Blue | Green | 30 | 0 | 0 | 0 | 0 | 0 | 30 | n/a | n/a | n/a |
| 8 | 11 | Blue | Blue-Green-Red | 30 | 0 | 0 | 0 | 0 | 0 | 30 | n/a | n/a | n/a |
| 8 | 13 | Blue | Blue-Red-Yellow | 30 | 0 | 0 | 0 | 0 | 0 | 30 | n/a | n/a | n/a |
| 8 | 16 | Blue | Red | 30 | 0 | 0 | 0 | 0 | 0 | 30 | n/a | n/a | n/a |
| 8 | 19 | Blue | Blue-Green-2 | 30 | 0 | 0 | 0 | 0 | 0 | 30 | n/a | n/a | n/a |
| 9 | 10 | Green-Red-Yellow | Green | 30 | 30 | 30 | 10 | 20 | 0 | 0 | 33.3% [17.3%, 49.3%] | 66.7% [50.7%, 82.7%] | 0.0% |
| 9 | 11 | Green-Red-Yellow | Blue-Green-Red | 30 | 30 | 30 | 10 | 20 | 0 | 0 | 33.3% [17.3%, 49.3%] | 66.7% [50.7%, 82.7%] | 0.0% |
| 9 | 13 | Green-Red-Yellow | Blue-Red-Yellow | 30 | 30 | 30 | 13 | 17 | 0 | 0 | 43.3% [26.6%, 60.0%] | 56.7% [40.0%, 73.4%] | 0.0% |
| 9 | 16 | Green-Red-Yellow | Red | 30 | 0 | 0 | 0 | 0 | 0 | 30 | n/a | n/a | n/a |
| 9 | 19 | Green-Red-Yellow | Blue-Green-2 | 30 | 0 | 0 | 0 | 0 | 0 | 30 | n/a | n/a | n/a |
| 10 | 11 | Green | Blue-Green-Red | 30 | 30 | 30 | 9 | 21 | 0 | 0 | 30.0% [14.4%, 45.6%] | 70.0% [54.4%, 85.6%] | 0.0% |
| 10 | 13 | Green | Blue-Red-Yellow | 30 | 30 | 30 | 23 | 7 | 0 | 0 | 76.7% [62.1%, 91.2%] | 23.3% [8.8%, 37.9%] | 0.0% |
| 10 | 16 | Green | Red | 30 | 0 | 0 | 0 | 0 | 0 | 30 | n/a | n/a | n/a |
| 10 | 19 | Green | Blue-Green-2 | 30 | 0 | 0 | 0 | 0 | 0 | 30 | n/a | n/a | n/a |
| 11 | 13 | Blue-Green-Red | Blue-Red-Yellow | 30 | 30 | 30 | 22 | 8 | 0 | 0 | 73.3% [58.2%, 88.5%] | 26.7% [11.5%, 41.8%] | 0.0% |
| 11 | 16 | Blue-Green-Red | Red | 30 | 0 | 0 | 0 | 0 | 0 | 30 | n/a | n/a | n/a |
| 11 | 19 | Blue-Green-Red | Blue-Green-2 | 30 | 0 | 0 | 0 | 0 | 0 | 30 | n/a | n/a | n/a |
| 13 | 16 | Blue-Red-Yellow | Red | 30 | 0 | 0 | 0 | 0 | 0 | 30 | n/a | n/a | n/a |
| 13 | 19 | Blue-Red-Yellow | Blue-Green-2 | 30 | 0 | 0 | 0 | 0 | 0 | 30 | n/a | n/a | n/a |
| 16 | 19 | Red | Blue-Green-2 | 30 | 0 | 0 | 0 | 0 | 0 | 30 | n/a | n/a | n/a |

## Orientation-specific results

| A | B | orient | A seat | A wins | B wins | drawn | planned | A win% (decisive) | A CI |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 2 | 0 | player0 | 0 | 15 | 0 | 15 | 0.0% ±10.2% |
| 1 | 2 | 1 | player1 | 14 | 1 | 0 | 15 | 93.3% ±14.3% |
| 1 | 4 | 0 | player0 | 1 | 14 | 0 | 15 | 6.7% ±14.3% |
| 1 | 4 | 1 | player1 | 10 | 5 | 0 | 15 | 66.7% ±21.6% |
| 1 | 6 | 0 | player0 | 4 | 11 | 0 | 15 | 26.7% ±20.5% |
| 1 | 6 | 1 | player1 | 12 | 3 | 0 | 15 | 80.0% ±19.1% |
| 1 | 7 | 0 | player0 | 6 | 9 | 0 | 15 | 40.0% ±22.2% |
| 1 | 7 | 1 | player1 | 12 | 3 | 0 | 15 | 80.0% ±19.1% |
| 1 | 8 | 0 | player0 | 0 | 0 | 0 | 15 | n/a |
| 1 | 8 | 1 | player1 | 0 | 0 | 0 | 15 | n/a |
| 1 | 9 | 0 | player0 | 7 | 8 | 0 | 15 | 46.7% ±22.5% |
| 1 | 9 | 1 | player1 | 8 | 7 | 0 | 15 | 53.3% ±22.5% |
| 1 | 10 | 0 | player0 | 1 | 14 | 0 | 15 | 6.7% ±14.3% |
| 1 | 10 | 1 | player1 | 12 | 3 | 0 | 15 | 80.0% ±19.1% |
| 1 | 11 | 0 | player0 | 2 | 13 | 0 | 15 | 13.3% ±17.1% |
| 1 | 11 | 1 | player1 | 15 | 0 | 0 | 15 | 100.0% ±10.2% |
| 1 | 13 | 0 | player0 | 0 | 15 | 0 | 15 | 0.0% ±10.2% |
| 1 | 13 | 1 | player1 | 11 | 4 | 0 | 15 | 73.3% ±20.5% |
| 1 | 16 | 0 | player0 | 0 | 0 | 0 | 15 | n/a |
| 1 | 16 | 1 | player1 | 0 | 0 | 0 | 15 | n/a |
| 1 | 19 | 0 | player0 | 0 | 0 | 0 | 15 | n/a |
| 1 | 19 | 1 | player1 | 0 | 0 | 0 | 15 | n/a |
| 2 | 4 | 0 | player0 | 14 | 1 | 0 | 15 | 93.3% ±14.3% |
| 2 | 4 | 1 | player1 | 4 | 11 | 0 | 15 | 26.7% ±20.5% |
| 2 | 6 | 0 | player0 | 12 | 3 | 0 | 15 | 80.0% ±19.1% |
| 2 | 6 | 1 | player1 | 3 | 12 | 0 | 15 | 20.0% ±19.1% |
| 2 | 7 | 0 | player0 | 15 | 0 | 0 | 15 | 100.0% ±10.2% |
| 2 | 7 | 1 | player1 | 0 | 15 | 0 | 15 | 0.0% ±10.2% |
| 2 | 8 | 0 | player0 | 0 | 0 | 0 | 15 | n/a |
| 2 | 8 | 1 | player1 | 0 | 0 | 0 | 15 | n/a |
| 2 | 9 | 0 | player0 | 14 | 1 | 0 | 15 | 93.3% ±14.3% |
| 2 | 9 | 1 | player1 | 1 | 14 | 0 | 15 | 6.7% ±14.3% |
| 2 | 10 | 0 | player0 | 14 | 1 | 0 | 15 | 93.3% ±14.3% |
| 2 | 10 | 1 | player1 | 3 | 12 | 0 | 15 | 20.0% ±19.1% |
| 2 | 11 | 0 | player0 | 12 | 3 | 0 | 15 | 80.0% ±19.1% |
| 2 | 11 | 1 | player1 | 3 | 12 | 0 | 15 | 20.0% ±19.1% |
| 2 | 13 | 0 | player0 | 15 | 0 | 0 | 15 | 100.0% ±10.2% |
| 2 | 13 | 1 | player1 | 1 | 14 | 0 | 15 | 6.7% ±14.3% |
| 2 | 16 | 0 | player0 | 0 | 0 | 0 | 15 | n/a |
| 2 | 16 | 1 | player1 | 0 | 0 | 0 | 15 | n/a |
| 2 | 19 | 0 | player0 | 0 | 0 | 0 | 15 | n/a |
| 2 | 19 | 1 | player1 | 0 | 0 | 0 | 15 | n/a |
| 4 | 6 | 0 | player0 | 7 | 8 | 0 | 15 | 46.7% ±22.5% |
| 4 | 6 | 1 | player1 | 7 | 8 | 0 | 15 | 46.7% ±22.5% |
| 4 | 7 | 0 | player0 | 10 | 5 | 0 | 15 | 66.7% ±21.6% |
| 4 | 7 | 1 | player1 | 7 | 8 | 0 | 15 | 46.7% ±22.5% |
| 4 | 8 | 0 | player0 | 0 | 0 | 0 | 15 | n/a |
| 4 | 8 | 1 | player1 | 0 | 0 | 0 | 15 | n/a |
| 4 | 9 | 0 | player0 | 7 | 8 | 0 | 15 | 46.7% ±22.5% |
| 4 | 9 | 1 | player1 | 8 | 7 | 0 | 15 | 53.3% ±22.5% |
| 4 | 10 | 0 | player0 | 4 | 11 | 0 | 15 | 26.7% ±20.5% |
| 4 | 10 | 1 | player1 | 10 | 5 | 0 | 15 | 66.7% ±21.6% |
| 4 | 11 | 0 | player0 | 1 | 14 | 0 | 15 | 6.7% ±14.3% |
| 4 | 11 | 1 | player1 | 14 | 1 | 0 | 15 | 93.3% ±14.3% |
| 4 | 13 | 0 | player0 | 7 | 8 | 0 | 15 | 46.7% ±22.5% |
| 4 | 13 | 1 | player1 | 10 | 5 | 0 | 15 | 66.7% ±21.6% |
| 4 | 16 | 0 | player0 | 0 | 0 | 0 | 15 | n/a |
| 4 | 16 | 1 | player1 | 0 | 0 | 0 | 15 | n/a |
| 4 | 19 | 0 | player0 | 0 | 0 | 0 | 15 | n/a |
| 4 | 19 | 1 | player1 | 0 | 0 | 0 | 15 | n/a |
| 6 | 7 | 0 | player0 | 8 | 7 | 0 | 15 | 53.3% ±22.5% |
| 6 | 7 | 1 | player1 | 5 | 10 | 0 | 15 | 33.3% ±21.6% |
| 6 | 8 | 0 | player0 | 0 | 0 | 0 | 15 | n/a |
| 6 | 8 | 1 | player1 | 0 | 0 | 0 | 15 | n/a |
| 6 | 9 | 0 | player0 | 4 | 11 | 0 | 15 | 26.7% ±20.5% |
| 6 | 9 | 1 | player1 | 7 | 8 | 0 | 15 | 46.7% ±22.5% |
| 6 | 10 | 0 | player0 | 1 | 14 | 0 | 15 | 6.7% ±14.3% |
| 6 | 10 | 1 | player1 | 13 | 2 | 0 | 15 | 86.7% ±17.1% |
| 6 | 11 | 0 | player0 | 4 | 11 | 0 | 15 | 26.7% ±20.5% |
| 6 | 11 | 1 | player1 | 14 | 1 | 0 | 15 | 93.3% ±14.3% |
| 6 | 13 | 0 | player0 | 6 | 9 | 0 | 15 | 40.0% ±22.2% |
| 6 | 13 | 1 | player1 | 8 | 7 | 0 | 15 | 53.3% ±22.5% |
| 6 | 16 | 0 | player0 | 0 | 0 | 0 | 15 | n/a |
| 6 | 16 | 1 | player1 | 0 | 0 | 0 | 15 | n/a |
| 6 | 19 | 0 | player0 | 0 | 0 | 0 | 15 | n/a |
| 6 | 19 | 1 | player1 | 0 | 0 | 0 | 15 | n/a |
| 7 | 8 | 0 | player0 | 0 | 0 | 0 | 15 | n/a |
| 7 | 8 | 1 | player1 | 0 | 0 | 0 | 15 | n/a |
| 7 | 9 | 0 | player0 | 7 | 8 | 0 | 15 | 46.7% ±22.5% |
| 7 | 9 | 1 | player1 | 10 | 5 | 0 | 15 | 66.7% ±21.6% |
| 7 | 10 | 0 | player0 | 3 | 12 | 0 | 15 | 20.0% ±19.1% |
| 7 | 10 | 1 | player1 | 10 | 5 | 0 | 15 | 66.7% ±21.6% |
| 7 | 11 | 0 | player0 | 1 | 14 | 0 | 15 | 6.7% ±14.3% |
| 7 | 11 | 1 | player1 | 15 | 0 | 0 | 15 | 100.0% ±10.2% |
| 7 | 13 | 0 | player0 | 0 | 15 | 0 | 15 | 0.0% ±10.2% |
| 7 | 13 | 1 | player1 | 10 | 5 | 0 | 15 | 66.7% ±21.6% |
| 7 | 16 | 0 | player0 | 0 | 0 | 0 | 15 | n/a |
| 7 | 16 | 1 | player1 | 0 | 0 | 0 | 15 | n/a |
| 7 | 19 | 0 | player0 | 0 | 0 | 0 | 15 | n/a |
| 7 | 19 | 1 | player1 | 0 | 0 | 0 | 15 | n/a |
| 8 | 9 | 0 | player0 | 0 | 0 | 0 | 15 | n/a |
| 8 | 9 | 1 | player1 | 0 | 0 | 0 | 15 | n/a |
| 8 | 10 | 0 | player0 | 0 | 0 | 0 | 15 | n/a |
| 8 | 10 | 1 | player1 | 0 | 0 | 0 | 15 | n/a |
| 8 | 11 | 0 | player0 | 0 | 0 | 0 | 15 | n/a |
| 8 | 11 | 1 | player1 | 0 | 0 | 0 | 15 | n/a |
| 8 | 13 | 0 | player0 | 0 | 0 | 0 | 15 | n/a |
| 8 | 13 | 1 | player1 | 0 | 0 | 0 | 15 | n/a |
| 8 | 16 | 0 | player0 | 0 | 0 | 0 | 15 | n/a |
| 8 | 16 | 1 | player1 | 0 | 0 | 0 | 15 | n/a |
| 8 | 19 | 0 | player0 | 0 | 0 | 0 | 15 | n/a |
| 8 | 19 | 1 | player1 | 0 | 0 | 0 | 15 | n/a |
| 9 | 10 | 0 | player0 | 6 | 9 | 0 | 15 | 40.0% ±22.2% |
| 9 | 10 | 1 | player1 | 11 | 4 | 0 | 15 | 73.3% ±20.5% |
| 9 | 11 | 0 | player0 | 4 | 11 | 0 | 15 | 26.7% ±20.5% |
| 9 | 11 | 1 | player1 | 9 | 6 | 0 | 15 | 60.0% ±22.2% |
| 9 | 13 | 0 | player0 | 7 | 8 | 0 | 15 | 46.7% ±22.5% |
| 9 | 13 | 1 | player1 | 9 | 6 | 0 | 15 | 60.0% ±22.2% |
| 9 | 16 | 0 | player0 | 0 | 0 | 0 | 15 | n/a |
| 9 | 16 | 1 | player1 | 0 | 0 | 0 | 15 | n/a |
| 9 | 19 | 0 | player0 | 0 | 0 | 0 | 15 | n/a |
| 9 | 19 | 1 | player1 | 0 | 0 | 0 | 15 | n/a |
| 10 | 11 | 0 | player0 | 3 | 12 | 0 | 15 | 20.0% ±19.1% |
| 10 | 11 | 1 | player1 | 9 | 6 | 0 | 15 | 60.0% ±22.2% |
| 10 | 13 | 0 | player0 | 11 | 4 | 0 | 15 | 73.3% ±20.5% |
| 10 | 13 | 1 | player1 | 3 | 12 | 0 | 15 | 20.0% ±19.1% |
| 10 | 16 | 0 | player0 | 0 | 0 | 0 | 15 | n/a |
| 10 | 16 | 1 | player1 | 0 | 0 | 0 | 15 | n/a |
| 10 | 19 | 0 | player0 | 0 | 0 | 0 | 15 | n/a |
| 10 | 19 | 1 | player1 | 0 | 0 | 0 | 15 | n/a |
| 11 | 13 | 0 | player0 | 13 | 2 | 0 | 15 | 86.7% ±17.1% |
| 11 | 13 | 1 | player1 | 6 | 9 | 0 | 15 | 40.0% ±22.2% |
| 11 | 16 | 0 | player0 | 0 | 0 | 0 | 15 | n/a |
| 11 | 16 | 1 | player1 | 0 | 0 | 0 | 15 | n/a |
| 11 | 19 | 0 | player0 | 0 | 0 | 0 | 15 | n/a |
| 11 | 19 | 1 | player1 | 0 | 0 | 0 | 15 | n/a |
| 13 | 16 | 0 | player0 | 0 | 0 | 0 | 15 | n/a |
| 13 | 16 | 1 | player1 | 0 | 0 | 0 | 15 | n/a |
| 13 | 19 | 0 | player0 | 0 | 0 | 0 | 15 | n/a |
| 13 | 19 | 1 | player1 | 0 | 0 | 0 | 15 | n/a |
| 16 | 19 | 0 | player0 | 0 | 0 | 0 | 15 | n/a |
| 16 | 19 | 1 | player1 | 0 | 0 | 0 | 15 | n/a |

## Descriptive deck leaderboard (NOT a rank)

> Deck-level win rates are descriptive only. Wilson CIs are only valid per matchup (conditioned on a decisive match within a fixed pairing). Do not use these to rank decks.

| deck | name | planned | decisive | W | L | drawn | incomplete | retried | games | W% (desc) | draw% (desc) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Red-Yellow | 330 | 240 | 47 | 193 | 0 | 90 | 90 | 569 | 19.6% | 0.0% |
| 2 | Green-Red | 330 | 240 | 215 | 25 | 0 | 90 | 90 | 548 | 89.6% | 0.0% |
| 4 | Blue-Red | 330 | 240 | 99 | 141 | 0 | 90 | 90 | 591 | 41.2% | 0.0% |
| 6 | Yellow | 330 | 240 | 95 | 145 | 0 | 90 | 90 | 567 | 39.6% | 0.0% |
| 7 | Green-Yellow | 330 | 240 | 71 | 169 | 0 | 90 | 90 | 577 | 29.6% | 0.0% |
| 8 | Blue | 330 | 0 | 0 | 0 | 0 | 330 | 330 | 0 | n/a | n/a |
| 9 | Green-Red-Yellow | 330 | 240 | 103 | 137 | 0 | 90 | 90 | 604 | 42.9% | 0.0% |
| 10 | Green | 330 | 240 | 152 | 88 | 0 | 90 | 90 | 575 | 63.3% | 0.0% |
| 11 | Blue-Green-Red | 330 | 240 | 179 | 61 | 0 | 90 | 90 | 586 | 74.6% | 0.0% |
| 13 | Blue-Red-Yellow | 330 | 240 | 119 | 121 | 0 | 90 | 90 | 615 | 49.6% | 0.0% |
| 16 | Red | 330 | 0 | 0 | 0 | 0 | 330 | 330 | 0 | n/a | n/a |
| 19 | Blue-Green-2 | 330 | 0 | 0 | 0 | 0 | 330 | 330 | 0 | n/a | n/a |

## SHA-256 checksums

```
96c25b2c261b4365c578565a80bb895d35d77cc4c7c5a29cf87216336034a039  CONFIG.json
110a96ab6314c4069bdeeaa061d2ba632737b033c573706ae97d808fb4d964de  DECK_LEADERBOARD.csv
b100db3df4c4612866366e76653abdc8b4dbbe56154cd343d1f803f098b72c74  EXECUTION_LOG.json
8b26595b51e7552b8295447daea355402bd1d6312ec1e04dd8c3ba9696abe1dd  FINAL_VERIFICATION_REPORT.md
b42efd1e97bc41ced4221dc78bf5b7eda06271365827efefc3c908213c11a312  MATCHUP_RESULTS.csv
2b6712077a87eaca5d2cc5aec8006fca5a1700817c7721311cb21537c11d8d4c  MATCH_RESULTS.json
2a8ac4a82a2f40b7e44d892f691087b4f4df211f2503f37fbfdfdd5b09064775  ORIENTATION_RESULTS.csv
c5eba46564fe1c7faf618fbc34acdbd6b4ead6012693c3909b28e0e7c076441f  SEED_INVENTORY.csv
```

---
_Phase 6.3 BO3 matchup evaluation. 1080/1980 matches completed; 1080 decisive, 0 drawn, 900 incomplete, 900 retried._