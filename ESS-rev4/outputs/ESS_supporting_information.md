# Supporting Information for "How fixed delays and archive timestamps change GFS cloud inputs in historical forecast replay"

Leonardo Bertolucci

Independent Researcher

## Contents

Tables S1–S8 and Figure S1. All tables are generated from the deposited analysis output; all interpretation and all cited references are in the main manuscript. A case is one target–lead pair (1,920 per rule); a distinct comparison is one (target time, fixed-delay cycle, Policy B cycle) triple; pp = percentage points.

## Table S1. Delay curve, 150–300 minutes in 5-minute steps

Switched cases select a different cycle from Policy B; newer and older give the direction of the fixed-delay cycle relative to Policy B. Cloud columns are given only where every switched selection uses decoded cycles; other delays are switch rates only (dash).

| Delay (min) | Switched cases (%) | Newer | Older | Cycles decoded | Comparisons | Median pp | ≥10 pp: comparisons (cases) |
|---|---|---|---|---|---|---|---|
| 150 | 571 (29.74) | 571 | 0 | yes | 194 | 6.33 | 32 (96) |
| 155 | 379 (19.74) | 379 | 0 | yes | 194 | 6.33 | 32 (64) |
| 160 | 379 (19.74) | 379 | 0 | yes | 194 | 6.33 | 32 (64) |
| 165 | 379 (19.74) | 379 | 0 | yes | 194 | 6.33 | 32 (64) |
| 170 | 379 (19.74) | 379 | 0 | yes | 194 | 6.33 | 32 (64) |
| 175 | 379 (19.74) | 379 | 0 | yes | 194 | 6.33 | 32 (64) |
| 180 | 379 (19.74) | 379 | 0 | yes | 194 | 6.33 | 32 (64) |
| 185 | 187 (9.74) | 187 | 0 | yes | 184 | 6.41 | 32 (32) |
| 190 | 187 (9.74) | 187 | 0 | yes | 184 | 6.41 | 32 (32) |
| 195 | 187 (9.74) | 187 | 0 | yes | 184 | 6.41 | 32 (32) |
| 200 | 187 (9.74) | 187 | 0 | yes | 184 | 6.41 | 32 (32) |
| 205 | 187 (9.74) | 187 | 0 | yes | 184 | 6.41 | 32 (32) |
| 210 | 187 (9.74) | 187 | 0 | yes | 184 | 6.41 | 32 (32) |
| 215 | 15 (0.78) | 5 | 10 | yes | 14 | 5.39 | 0 (0) |
| 220 | 15 (0.78) | 5 | 10 | yes | 14 | 5.39 | 0 (0) |
| 225 | 15 (0.78) | 5 | 10 | yes | 14 | 5.39 | 0 (0) |
| 230 | 15 (0.78) | 5 | 10 | yes | 14 | 5.39 | 0 (0) |
| 235 | 15 (0.78) | 5 | 10 | yes | 14 | 5.39 | 0 (0) |
| 240 | 15 (0.78) | 5 | 10 | yes | 14 | 5.39 | 0 (0) |
| 245 | 201 (10.47) | 2 | 199 | no | – | – | – |
| 250 | 201 (10.47) | 2 | 199 | no | – | – | – |
| 255 | 201 (10.47) | 2 | 199 | no | – | – | – |
| 260 | 201 (10.47) | 2 | 199 | no | – | – | – |
| 265 | 201 (10.47) | 2 | 199 | no | – | – | – |
| 270 | 201 (10.47) | 2 | 199 | no | – | – | – |
| 275 | 295 (15.36) | 1 | 294 | no | – | – | – |
| 280 | 295 (15.36) | 1 | 294 | no | – | – | – |
| 285 | 295 (15.36) | 1 | 294 | no | – | – | – |
| 290 | 295 (15.36) | 1 | 294 | no | – | – | – |
| 295 | 295 (15.36) | 1 | 294 | no | – | – | – |
| 300 | 295 (15.36) | 1 | 294 | no | – | – | – |

Minimum: 15 cases (0.78%) at 215–240 minutes; date-cluster interval of the minimum rate 0.21–1.46% (seed 20261206). Across all 10,000 resamples the lowest best-match delay ranged from 215 to 215 minutes and the highest from 240 to 240 minutes. Delays within 1 percentage point of the minimum: 215–240 minutes. The 31 delays produce 6 distinct sets of selections.

## Table S2. Switches and revisions of at least 10 pp by lead, per case and per distinct comparison

Part A counts cases (384 per lead). At a single lead, cases and comparisons coincide.

| Lead (min) | 180 min: switched | 180 min: ≥10 pp | 210 min: switched | 210 min: ≥10 pp | 240 min: switched | 240 min: ≥10 pp |
|---|---|---|---|---|---|---|
| 30 | 92 | 18 | 92 | 18 | 8 | 0 |
| 60 | 188 | 32 | 92 | 14 | 4 | 0 |
| 90 | 96 | 14 | 0 | 0 | 0 | 0 |
| 120 | 1 | 0 | 1 | 0 | 1 | 0 |
| 180 | 2 | 0 | 2 | 0 | 2 | 0 |
| All leads (cases) | 379 | 64 | 187 | 32 | 15 | 0 |

Part B lists each distinct comparison once, under the set of leads at which it is switched; all leads of one comparison share the same cloud difference.

| Leads switched (min) | 180 min: comparisons | 180 min: ≥10 pp | 210 min: comparisons | 210 min: ≥10 pp | 240 min: comparisons | 240 min: ≥10 pp |
|---|---|---|---|---|---|---|
| 30 | – | – | 90 | 18 | 8 | 0 |
| 30, 60 | 90 | 18 | 2 | 0 | – | – |
| 30, 60, 90 | 2 | 0 | – | – | – | – |
| 60 | 6 | 0 | 90 | 14 | 4 | 0 |
| 60, 90 | 90 | 14 | – | – | – | – |
| 90 | 4 | 0 | – | – | – | – |
| 120, 180 | 1 | 0 | 1 | 0 | 1 | 0 |
| 180 | 1 | 0 | 1 | 0 | 1 | 0 |
| All (distinct comparisons) | 194 | 32 | 184 | 32 | 14 | 0 |

Every 210-minute comparison is also a 180-minute comparison with an identical cloud difference; the 180-minute delay adds 10 comparisons (largest 9.39 pp) and reaches 182 of the shared comparisons at one additional lead. A dash means that the lead set does not occur at that delay.

## Table S3. Switches by issue offset and direction

Issue offset is the issue time minus the start of the most recent six-hourly cycle. Entries are newer/older switched cases. Policy A gives the cases in which selection by initialization time alone differs from Policy B.

| Issue offset (min) | Cases | 180 min newer/older | 210 min newer/older | 240 min newer/older | Policy A changed | Leads at this offset |
|---|---|---|---|---|---|---|
| 0 | 192 | 0/0 | 0/0 | 0/0 | 192 | 60, 90 |
| 30 | 192 | 0/0 | 0/0 | 0/0 | 192 | 30, 60 |
| 60 | 192 | 0/0 | 0/0 | 0/0 | 192 | 30, 180 |
| 90 | 96 | 0/0 | 0/0 | 0/0 | 96 | 180 |
| 120 | 96 | 0/0 | 0/0 | 0/0 | 96 | 120 |
| 150 | 192 | 0/0 | 0/0 | 0/0 | 192 | 90, 120 |
| 180 | 192 | 192/0 | 0/0 | 0/0 | 192 | 60, 90 |
| 210 | 192 | 182/0 | 182/0 | 0/10 | 182 | 30, 60 |
| 240 | 192 | 3/0 | 3/0 | 3/0 | 3 | 30, 180 |
| 270 | 96 | 1/0 | 1/0 | 1/0 | 1 | 180 |
| 300 | 96 | 1/0 | 1/0 | 1/0 | 1 | 120 |
| 330 | 192 | 0/0 | 0/0 | 0/0 | 0 | 90, 120 |

## Table S4. Archive timestamps of the required GRIB files

LastModified minus cycle initialization, in minutes, for the 1,728 required GRIB files (432 per cycle hour, 864 per year).

| Group | Files | Minimum | 10th percentile | Median | 90th percentile | Maximum |
|---|---|---|---|---|---|---|
| All files | 1,728 | 208.1 | 212.9 | 217.5 | 224.8 | 313.1 |
| 00 UTC cycles | 432 | 211.2 | 214.8 | 219.0 | 226.9 | 237.1 |
| 06 UTC cycles | 432 | 208.1 | 211.2 | 215.2 | 219.9 | 306.3 |
| 12 UTC cycles | 432 | 209.0 | 212.4 | 216.3 | 222.0 | 310.6 |
| 18 UTC cycles | 432 | 210.3 | 215.3 | 219.5 | 225.9 | 313.1 |
| 2024 | 864 | 208.1 | 211.9 | 216.4 | 222.4 | 313.1 |
| 2025 | 864 | 209.2 | 213.9 | 218.4 | 230.8 | 238.9 |
| Newest cycle per case (gate time) | 1,920 | 208.1 | 211.0 | 215.3 | 228.5 | 313.1 |

Files at or before 210 minutes: 31; after 240 minutes: 13; at or before 180 minutes: 0. Index files followed their GRIB files by 19–322 s (median 28 s); no index preceded its GRIB file. All 1,728 GRIB/index ETag pairs are plain 32-digit hexadecimal strings. Saved listings for 192 cycles match objects.csv for all 1,728 files, and the HTTP receipts of all 674 decoded ranges report the same LastModified and ETag.

## Table S5. Cycles with required files later than 240 minutes

| Cycle (UTC) | Required files in panel | Of which >240 min | Late files (forecast hour = minutes) | Listed GRIB files f000–f099 | Of which >240 min | Listing median (min) |
|---|---|---|---|---|---|---|
| 2024-04-15 18 | 4 | 4 | f001=311.9; f002=312.3; f004=312.4; f005=313.1 | 100 | 100 | 312.5 |
| 2024-10-15 06 | 12 | 3 | f001=277.1; f010=277.7; f013=306.3 | 100 | 39 | 236.6 |
| 2024-10-15 12 | 8 | 6 | f001=304.4; f005=293.5; f007=310.6; f008=310.4; f010=301.2; f011=248.1 | 100 | 80 | 295.9 |

The 5 newer switches at 240 minutes use the cycles 2024-04-15 18 UTC, 2024-10-15 12 UTC. Policy C (index timestamps also required) changed 6 selections; in each, an index file was written 10–29 s after the issue time.

## Table S6. Sensitivity of revision counts to the panel half and the threshold

Distinct comparisons by half of the cycle blocks (original half: 00 and 12 UTC blocks in odd months, 06 and 18 UTC in even months; added half: the complementary blocks; 960 cases each).

| Delay | Half | Switched cases | Distinct comparisons | Median pp | ≥9.5 pp | ≥10 pp | ≥10.5 pp |
|---|---|---|---|---|---|---|---|
| 180 min | original | 192 | 98 | 5.73 | 14 | 10 | 8 |
| 180 min | added | 187 | 96 | 6.81 | 28 | 22 | 19 |
| 180 min | both | 379 | 194 | 6.33 | 42 | 32 | 27 |
| 210 min | original | 96 | 94 | 5.73 | 14 | 10 | 8 |
| 210 min | added | 91 | 90 | 7.00 | 28 | 22 | 19 |
| 210 min | both | 187 | 184 | 6.41 | 42 | 32 | 27 |
| 240 min | original | 8 | 7 | 4.81 | 0 | 0 | 0 |
| 240 min | added | 7 | 7 | 5.97 | 0 | 0 | 0 |
| 240 min | both | 15 | 14 | 5.39 | 0 | 0 | 0 |

## Table S7. Intervals and Monte Carlo sensitivity

All intervals: 10,000 resamples of the 24 target dates, seed 20261206. The last column gives the range of each endpoint over seeds 1–20. Switch-rate intervals reflect only date-to-date variation in archive timestamps around the fixed issue offsets of this design.

| Statistic | Delay | Estimate | Interval | Endpoint ranges over seeds |
|---|---|---|---|---|
| Switched cases (%) | 180 min | 19.74 | 19.11–20.36 | 19.11–19.11; 20.36–20.42 |
| Switched cases (%) | 210 min | 9.74 | 9.11–10.36 | 9.11–9.11; 10.36–10.42 |
| Switched cases (%) | 240 min | 0.78 | 0.21–1.46 | 0.21–0.21; 1.46–1.51 |
| Median per comparison (pp) | 180 min | 6.33 | 5.46–7.44 | 5.45–5.49; 7.44–7.53 |
| Median per comparison (pp) | 210 min | 6.41 | 5.42–7.64 | 5.42–5.46; 7.64–7.67 |
| Median per comparison (pp) | 240 min | 5.39 | 3.95–8.46 | 3.95–3.95; 7.58–8.46 |
| Node values ≥50 pp (%) | 180 min | 3.7 | 2.8–4.7 | – |
| Node values ≥50 pp (%) | 210 min | 3.8 | 2.8–4.7 | – |
| Node values ≥50 pp (%) | 240 min | 2.9 | 0.7–5.6 | – |

At 240 minutes, 7 of 10,000 resamples (seed 20261206) contained no switched comparison and are omitted from its conditional intervals; over seeds 1–20 this number ranged from 3 to 17.

## Table S8. The 18 fixed extraction nodes

The nodes are the crossings of three latitudes (50°, 60° and 70°N) and six longitudes (150°W, 100°W, 50°W, 0°, 40°E and 100°E), selected test locations on the 0.25° GFS grid listed in the study design note included in the deposited review package; they are not area-weighted and were not chosen by aurora occurrence or cloud climatology. Each value was read at the exact grid point, and all 18 nodes have equal weight in each case mean.

| Node | Latitude (°N) | Longitude (°E, −180 to 180) | Longitude |
|---|---|---|---|
| 1 | 50 | -150 | 150°W |
| 2 | 50 | -100 | 100°W |
| 3 | 50 | -50 | 50°W |
| 4 | 50 | 0 | 0° |
| 5 | 50 | 40 | 40°E |
| 6 | 50 | 100 | 100°E |
| 7 | 60 | -150 | 150°W |
| 8 | 60 | -100 | 100°W |
| 9 | 60 | -50 | 50°W |
| 10 | 60 | 0 | 0° |
| 11 | 60 | 40 | 40°E |
| 12 | 60 | 100 | 100°E |
| 13 | 70 | -150 | 150°W |
| 14 | 70 | -100 | 100°W |
| 15 | 70 | -50 | 50°W |
| 16 | 70 | 0 | 0° |
| 17 | 70 | 40 | 40°E |
| 18 | 70 | 100 | 100°E |

![Figure S1](figures/figure_s1_delay_sweep.png)

**Figure S1.** Delay sweep at 1-minute resolution from 120 to 360 minutes. (a) Exact replay of the panel: every delay from 211 to 240 minutes gives the minimum of 15 switched cases. (b) Uniform-offset model, holding each case's gate time and spreading the issue offset uniformly over the six-hour cycle: the minimum is at 215 minutes (1.42%); weighting each file instead of each case gives 217 minutes. Shifting all panel issue offsets by 0–29 minutes moves the lowest best-match delay between 187 and 216 minutes and the highest between 216 and 245 minutes.
