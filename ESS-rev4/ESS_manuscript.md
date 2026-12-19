# How fixed delays and archive timestamps change GFS cloud inputs in historical forecast replay

Technical Reports: Methods

Leonardo Bertolucci

Independent Researcher

Corresponding author: Leonardo Bertolucci (leonardobertolucci1027@gmail.com)

ORCID: 0009-0005-1247-6422

## Key Points

- In this panel, fixed delays of 215 to 240 minutes best matched an archive-timestamp gate; shorter delays used forecasts not yet archived.

- Issue times on a 30-minute grid made switching step-shaped; for issue times spread evenly over a cycle, 215 minutes fit best.

- Switches swapped one forecast cycle for the next; replay studies should state their availability rule and test sensitivity to it.

## Abstract

Historical replays of forecast archives must decide which forecast cycle was usable at each simulated issue time. Using the archive of the U.S. Global Forecast System (GFS), we compared fixed delays after cycle initialization with a gate that admits a cycle only when the current archive timestamps of its required files precede the issue time. The panel had 1,920 target–lead cases (24 dates × 16 targets × 5 leads of 30–180 minutes; 18 grid nodes per case) of instantaneous total cloud cover. Archive timestamps fell 208–313 minutes after initialization (median 217.5). On a delay curve from 150 to 300 minutes in 5-minute steps, fixed delays disagreed with the gate least at 215–240 minutes (0.78% of cases; date-cluster interval 0.21–1.46%). Shorter delays always selected newer cycles than the gate, cycles not yet archived at the issue time (19.7% of cases at 180 minutes, 9.7% at 210); longer delays mostly selected older ones. The curve is step-shaped because issue times fell on a 30-minute grid; with issue times spread uniformly over the cycle, 215 minutes fit best (1.42% disagreement). Each switch replaced a forecast by the one from the adjacent 6-hour cycle. Per distinct comparison, median case-mean differences were 6.3 and 6.4 percentage points at 180 and 210 minutes, and single-node differences reached 95.5 points. Archive timestamps describe current objects, not original delivery, so the gate is a reference rather than ground truth. Replay studies should state their availability rule and test sensitivity to it.

## Plain Language Summary

When researchers test a forecasting method on past events, they must pretend to stand at a past moment and use only the weather forecast that would have been ready then. Forecast files carry timestamps from the archive that stores them, which may not show when a forecast first became available. We compared a rule based on those timestamps with simpler rules that wait a fixed time after the forecast model starts. In our sample, waiting between about three and a half and four hours agreed with the timestamp rule most often. Waiting three hours sometimes used a forecast that the archive did not yet hold, and waiting longer than four hours often used an older forecast than necessary. How often the rules disagreed depended strongly on the exact clock times we tested, so the best waiting time is a property of this sample, not a general constant. When the rules disagreed, the cloud forecast changed by several percentage points on average, and by much more at single locations. Studies that replay forecasts should say which rule they used and show whether it matters.

Keywords: forecast archives; historical replay; vintage selection; data leakage; cloud cover; numerical weather prediction

## 1 Introduction

Statistical models that take numerical weather prediction (NWP) output as input have a long history, beginning with model output statistics, which relate quantities forecast by a numerical model to observed weather elements such as cloud amount (Glahn & Lowry, 1972). Their statistical and machine-learning successors are usually developed by replaying archived forecasts. At each simulated issue time the replay must supply the forecast that a user could actually have had. If it supplies a forecast that was initialized but not yet disseminated, the evaluation quietly uses information from the future. Such leakage, the use of information that would not legitimately be available when the prediction is made, is a recognized source of optimistic results in data mining and machine-learning-based science (Kapoor & Narayanan, 2023; Kaufman et al., 2012).

The problem has a long history outside meteorology. Macroeconomic forecasters distinguish the "vintage" of data available on a given date from later revised data, and real-time data sets were built so that forecasts could be evaluated with the information available at the time (Croushore & Stark, 2001). Forecast accuracy measured with latest-available data can differ from accuracy measured with real-time vintages (Stark & Croushore, 2002).

Weather-forecast archives raise a related question about timing rather than revision. A cycle of an NWP model such as the U.S. Global Forecast System (GFS) is labeled by its initialization time, but its output is produced and disseminated later. The production status page of the Central Operations of the National Centers for Environmental Prediction (NCEP) currently lists 30-day average start times for the forecast step of the GFS 3 h 22 min to 3 h 26 min after the four nominal cycle times, with the first listed product group ("12hr products") completed 3 h 39 min to 3 h 44 min after them (NCEP Central Operations, n.d.-a); these are current averages, not a record of past delivery. The National Oceanic and Atmospheric Administration (NOAA) Operational Model Archive and Distribution System (NOMADS) provides NCEP's operational data sets as they are being generated (National Centers for Environmental Prediction [NCEP], n.d.), and in 2020 NCEP changed when model data are made available on NOMADS and its file transfer protocol (FTP) services, while other dissemination channels were not affected (National Weather Service, 2020). Other centers publish dissemination schedules; the European Centre for Medium-Range Weather Forecasts (ECMWF), for example, lists the time at which transfer of each forecast step begins (ECMWF, n.d.). The delay that a replay should assume therefore depends on the product, the dissemination route and the period.

Benchmarks for data-driven weather models fix evaluation protocols (Rasp et al., 2024), and some tools now let users impose a forecast latency when selecting vintages (WeatherBench-X Contributors, n.d.). Reforecasts, retrospective forecasts made with a fixed model version, support statistical calibration (Hamill et al., 2004, 2013) but are not records of operational delivery. NOAA's partnerships with commercial cloud providers made large NOAA archives publicly available in the cloud (Ansari et al., 2018), including the GFS copy on Amazon Web Services (National Oceanic and Atmospheric Administration [NOAA], n.d.). Access tools retrieve these files by initialization time and forecast hour; Herbie, for example, finds the latest available cycle by checking whether data exist and stepping back one cycle at a time (Blaylock, 2026). Applied to a historical date, such an existence check sees today's archive, which holds every past cycle. The archive exposes object metadata, including a last-modified time, but this metadata describes the current archive objects rather than the original dissemination (Amazon Web Services, n.d.). Replay studies without delivery records must therefore assume an availability rule, such as a fixed delay after initialization.

When a replay swaps one cycle for the next, the input changes by the revision between successive forecasts for the same valid time. Such run-to-run changes have been studied as forecast "jumpiness" (Zsoter et al., 2009) and summarized with a flip-flop index (Griffiths et al., 2019), and lagged-average forecasting treats successive cycles as ensemble members (Hoffman & Kalnay, 1983). The cloud differences reported here are revisions of this kind, not forecast errors.

This report quantifies how much the availability assumption matters for one input. We compare fixed cycle delays with a gate based on current archive timestamps, holding target and valid times fixed, and measure how often the selected GFS cycle changes, in which direction, and by how much total cloud cover changes when it does. Our motivating application is forecasting where the aurora can be seen from the ground, which can be checked against citizen-science reports such as those collected by Aurorasaurus (Case et al., 2016; MacDonald et al., 2015). Because clouds block the view, such forecasts need cloud inputs at short leads; we do not evaluate that application here.

## 2 Methods

### 2.1 Panel

The panel used the fifteenth day of each month in 2024–2025 (24 UTC dates). Targets were placed at +60, +90, +240 and +270 minutes within each six-hour cycle block, so that each block contributes early and late positions and both whole-hour and half-hour targets. For each of five leads (30, 60, 90, 120 and 180 minutes), issue time was target time minus lead. A case is one target–lead pair: 24 dates × 16 targets × 5 leads gives 1,920 cases, and each case has 18 nodes. The issue offset of a case is its issue time minus the start of the most recent six-hourly cycle. Because targets and leads are multiples of 30 minutes, every issue offset in the panel is a multiple of 30 minutes between 0 and 330 minutes. Cloud values were extracted at 18 fixed nodes, the GFS grid points at 50°, 60° and 70°N and longitudes 150°W, 100°W, 50°W, 0°, 40°E and 100°E (Supporting Information Table S8).

### 2.2 Selection rules

A qualifying candidate cycle cannot be initialized after issue time, must be no more than 24 hours old, and must have positive forecast hours. Its required objects are the 0.25° GRIB2 files (gridded binary, edition 2) whose forecast hour equals the target's valid hour minus the cycle's initialization: one file for a whole-hour target, and both adjacent hourly files from the same cycle for a half-hour target, whose two values are compared separately without temporal interpolation. Each required file must have an index entry for the cloud field. Within a comparison the valid time is fixed, but because the two compared cycles are 6 hours apart, their forecast hours differ by 6 hours.

Policy B, the archive-timestamp gate, selects the newest qualifying cycle for which the LastModified time of every required file (the whole object, not the cloud record) lies between cycle initialization and issue time; a timestamp equal to the issue time is admitted. The fixed-delay rules select the newest qualifying cycle initialized at least a given delay before issue time. These delays are assumptions, not measured service latencies. A switch occurs when a fixed-delay rule and Policy B select different cycles. A switch is newer when the fixed rule selects a later cycle than Policy B, so that at least one required file was not yet in the archive at the issue time, and older when it selects an earlier cycle than Policy B had already admitted. Two further rules serve as references: Policy A selects the newest qualifying cycle by initialization time alone, a baseline with no availability delay at all, and Policy C additionally requires each required index file to meet the Policy B test.

### 2.3 Data and field

We used the public GFS archive on Amazon Web Services (NOAA, n.d.). Archive listings were saved for 192 cycles, and the replay used the LastModified times and entity tags (ETags) of 1,728 candidate GRIB files and their index files. Before comparing values we matched the ETag, byte range, field identity, timestamps and grid coordinates of 674 decoded GRIB byte ranges. The field is instantaneous total cloud cover over the entire atmosphere (GRIB2 parameter TCDC, level "entire atmosphere", record "N hour fcst"). The same files also carry a time-averaged total cloud field ("0–N hour ave fcst"), which we did not use (NCEP Central Operations, n.d.-b). We found one GFS upgrade notice within the panel period, to version 16.3.16 on 2 July 2024, which added an observation-monitoring job and states that it does not affect GFS scientific results (National Weather Service, 2024). An upgrade to version 16.4.0 was proposed in April 2025 (National Weather Service, 2025); we did not establish whether it took effect within the panel period. Version changes would alter cloud values but not the selection logic.

The study was decoded in two halves of the cycle blocks. The original half used the 00 and 12 UTC blocks in odd-numbered months and the 06 and 18 UTC blocks in even-numbered months, so that every date, lead, target phase and node appears in it; the added half covered the complementary blocks.

### 2.4 Delay curve

For every fixed delay from 150 to 300 minutes in 5-minute steps we replayed all 1,920 cases and counted switches and their direction; the Supporting Information repeats this at 1-minute resolution from 120 to 360 minutes. The best-match delay is the delay with the fewest switches; we also report the range of delays whose switch rate is within 1 percentage point of that minimum. Both describe this panel only. Cloud differences were computed only for delays whose switched selections use cycles that had already been decoded; the other delays are reported as switch rates only.

Because the issue offsets of the panel lie on a 30-minute grid, the switch rate can change only when the delay crosses a multiple of 30 minutes, so the curve is step-shaped. To see what the timestamps imply for issue times that do not fall on this grid, we also used a uniform-offset model. For each case we kept the gate time of its newest cycle, the latest LastModified of its required files minus initialization, and let the issue offset range uniformly over the six-hour cycle. A fixed delay d and the gate then disagree on a fraction |d − g|/360 of the cycle for gate time g, newer when d is below g and older when it is above. At the panel's own offsets this model reproduced the exact replay at every delay from 120 to 360 minutes.

### 2.5 Units of analysis and statistics

For each case we took the absolute cloud difference at each node and hourly member, averaged equally across nodes within each member, then equally across members. We report two units. Switching rates use cases (1,920 per rule), the unit a replay experiences. Cloud-difference statistics use distinct comparisons: a target paired with a specific fixed-delay cycle and Policy B cycle. Several leads of the same target can select the same pair of cycles and therefore produce identical cloud differences; counting them once avoids inflating apparent large differences. We also report node-level differences, one value per node and hourly member of each distinct comparison, because case means hide differences at single points.

Intervals come from 10,000 resamples of whole target dates, pooled with multiplicity, and report the 2.5th and 97.5th percentiles; every interval uses random seed 20261206, and seeds 1–20 were used only to measure Monte Carlo sensitivity (Supporting Information Table S7). For switch rates, these intervals reflect only date-to-date variation in archive timestamps around the fixed issue offsets, conditional on this design. The 10-point threshold for a large revision is descriptive, not an impact threshold, so we also report counts over a range of thresholds and separately for each half of the panel.

## 3 Results

### 3.1 Delay curve and direction of switches

The switch rate fell in steps from 29.7% of cases at 150 minutes to 19.7% at 155–180 minutes and 9.7% at 185–210 minutes, reached its minimum of 0.78% (15 of 1,920 cases; date-cluster interval 0.21–1.46%) at 215–240 minutes, and rose to 10.5% at 245–270 minutes and 15.4% at 275–300 minutes (Figure 1a; Supporting Information Table S1). The best-match range was 215–240 minutes in every resample, and the range of delays within 1 percentage point of the minimum was the same 215–240 minutes. At 1-minute resolution every delay from 211 to 240 minutes made identical selections.

The direction of switches changed across the minimum. At every delay from 150 to 210 minutes all switches were newer: the fixed rule used a cycle that the archive did not yet hold at the issue time (379 of 379 cases at 180 minutes and 187 of 187 at 210). At 215–240 minutes, 5 of the 15 switches were newer and 10 were older. From 245 to 300 minutes nearly all switches were older (199 of 201 cases at 245–270 minutes and 294 of 295 at 275–300 minutes), so the fixed rule used an older forecast than the gate allowed.

Switching depended on issue offset rather than on lead itself (Figure 1b; Supporting Information Table S3). At 180 minutes, 192 of 192 cases at offset 180 and 182 of 192 at offset 210 switched; at 210 minutes, 182 of the 192 cases at offset 210 switched; at 240 minutes, 10 of the 192 cases at offset 210 switched, all to an older cycle, because the gate times of their newest cycle were 208.72–209.95 minutes. Every other offset had at most 3 switched cases at any of the three delays.

The panel's grid determines these rates. In the uniform-offset model, the best single delay was 215 minutes, with an expected disagreement of 1.42% (1.10% newer, 0.32% older). Expected disagreement was 10.5% at 180 minutes (all newer), 2.19% at 210 minutes and 6.80% at 240 minutes (6.48% older), so for evenly spread issue times 210 minutes was closer to the gate than 240 minutes (Supporting Information Figure S1). Weighting each file rather than each case moved the optimum to 217 minutes. Shifting all issue offsets of the panel by 0–29 minutes moved the lowest best-match delay between 187 and 216 minutes, and 210 minutes switched less often than 240 minutes at 24 of the 30 shifts.

### 3.2 Archive timestamps

The 1,728 required GRIB files had LastModified times 208.1–313.1 minutes after initialization (median 217.5; 10th–90th percentile 212.95–224.77), with 31 files at or before 210 minutes, 13 after 240 minutes and none before 180 minutes (Figure 2a; Supporting Information Table S4). Medians by cycle hour were 219.0 (00 UTC), 215.2 (06 UTC), 216.3 (12 UTC) and 219.5 minutes (18 UTC). The gate time of the newest cycle was at or before 210 minutes in 99 of the 1,920 cases, the reason 210 minutes sits on a knife edge in this design.

All 13 late files belonged to three cycles (Figure 2b; Supporting Information Table S5). In the archive listing of the 18 UTC cycle of 15 April 2024, all 100 files of forecast hours 0–99 were written more than 240 minutes after initialization (median 312.5 minutes), so the whole cycle was written late or rewritten. In the 06 and 12 UTC cycles of 15 October 2024, 39 and 80 of the 100 files were written after 240 minutes. All five newer switches at 240 minutes used one of these late cycles. Index files followed their GRIB files by 19–322 seconds (median 28). Adding index timestamps (Policy C) changed six selections, each because an index file was written 10–29 seconds after the issue time.

All 1,728 GRIB and 1,728 index ETags are 32-digit hexadecimal strings without a hyphenated suffix. For multipart uploads, LastModified is the time the upload began rather than when it ended (Amazon Web Services, n.d.); we could not confirm from that documentation how the ETag form relates to the upload method, so this caveat is not excluded. The LastModified time and ETag recorded when each of the 674 decoded ranges was retrieved matched the saved listings in every case.

Selecting by initialization time alone (Policy A) changed 1,339 of 1,920 selections (69.7%), exactly the cases whose issue offset was earlier than the gate time of the newest cycle.

### 3.3 Cloud differences

Every switch, at every delay, was between cycles 6 hours apart. Selected cycles had been decoded for all delays from 150 to 240 minutes but not for 245–300 minutes, which are reported as switch rates only. The 379, 187 and 15 switched cases at 180, 210 and 240 minutes correspond to 194, 184 and 14 distinct comparisons (1.95, 1.02 and 1.07 cases per comparison). Every 210-minute comparison is also a 180-minute comparison with the same cloud difference. The 180-minute delay reaches 182 of these 184 comparisons at one additional lead and adds 10 comparisons of its own, all below 10 points (Supporting Information Table S2). Among distinct comparisons, median case-mean absolute total-cloud differences were 6.33 (interval 5.46–7.44), 6.41 (5.42–7.64) and 5.39 percentage points (3.95–8.46), with interquartile ranges of 4.04–9.27, 4.04–9.35 and 3.95–6.53 points (Figure 3a). At 240 minutes the 4 newer comparisons had a median of 4.38 points and the 10 older ones 6.14 points.

Revisions of at least 10 points in the case mean occurred in 32 (16.5%; 8.3–25.5%), 32 (17.4%; 8.9–26.6%) and 0 comparisons; the 32 are the same comparisons at 180 and 210 minutes. They fell on 12 of the 24 dates and in 21 date–cycle-block combinations. Counted per case, they appear as 64, 32 and 0 because the 180-minute delay reaches each of them at two leads. This count is sensitive to the threshold: at 180 minutes, 42 comparisons reached at least 9.5 points and 27 at least 10.5 points (Figure 3c). It also depended on the half of the cycle blocks: 10 of 98 comparisons in the original half and 22 of 96 in the added half reached 10 points at 180 minutes, on the same dates (Supporting Information Table S6).

Node-level differences were more extreme than case means (Figure 3b). Of the 5,238, 4,986 and 378 node-and-member values at 180, 210 and 240 minutes, 56.5%, 56.1% and 64.3% did not change, the 90th percentiles were 25.5, 25.7 and 19.9 points, and 3.7%, 3.8% and 2.9% differed by at least 50 points (interval 2.8–4.7% at 180 minutes). These 50-point differences occurred in 107, 103 and 7 comparisons, and the largest was 95.5 points.

## 4 Discussion

### 4.1 What the best-match delay means

In this panel, fixed delays of 215–240 minutes reproduced the archive gate most closely, but that range is a property of the panel, not a general latency. Because the panel's issue offsets are multiples of 30 minutes, any delay between 211 and 240 minutes makes the same selections, and the panel cannot distinguish 216 minutes from 240. For evenly spread issue times the archive timestamps favor about 215 minutes, close to the median timestamp, and a 240-minute delay then disagrees with the gate in about 7% of cases, mostly by using a forecast older than necessary. Delays of 210 minutes or less never selected an older cycle here; every disagreement used a forecast not yet archived at the issue time, which is look-ahead relative to the gate. Long delays trade this look-ahead for staleness.

The timestamps are not a record of delivery. The few late cycles look like whole-cycle delays or later rewrites in the archive, and LastModified reports the most recent write. The NCEP production times quoted in the Introduction are current averages and do not cover 2024–2025, so they cannot tell us whether the archive copy was written before or after primary dissemination.

### 4.2 Recommendations for replay studies

1. State the availability rule used to select forecast vintages, including any delay assumed after initialization.
2. Report results under at least two plausible rules; in this panel the switch rate ranged from 0.78% to 29.7% of cases across the tested delays.
3. Report the direction of disagreement: a rule that selects newer cycles than the archive held at issue time risks look-ahead, and a rule that selects older cycles discards available information.
4. Describe the issue times relative to cycle start. A fixed issue grid can make one delay look better than it would for other issue times.
5. Count affected comparisons, not only affected cases, when several leads share one forecast, and show how counts of large differences change with the threshold.
6. Prefer delivery or receipt records when they exist; archive timestamps are a reference, not a record.

### 4.3 Limitations

LastModified describes current archive objects and can reflect creation or later modification; it cannot identify the original version, first publication, first successful retrieval, or dissemination via another route (Amazon Web Services, n.d.). Matching ETags and exact bytes ties the experiment to the pinned archive, not to what a user received at issue time. The cloud differences are revisions between cycles 6 hours apart, not errors; we did not compare either forecast with observations, so we cannot say which input is better. Large revisions are sparse and depend on the weather on the 24 sampled dates, as the difference between the two halves shows; the 18 nodes do not represent any area. Only instantaneous total cloud cover was examined, and neither forecast accuracy nor downstream skill was evaluated.

### 4.4 Conclusions

The rule used to decide which forecast was available changes which GFS cycle a replay uses. In this panel, fixed delays of 215–240 minutes best matched the archive-timestamp gate, delays of 210 minutes or less always selected newer cycles than the gate, and longer delays mostly selected older ones. The best delay depends on where issue times fall within the cycle; for evenly spread issue times it was about 215 minutes. When the rules disagreed, the cloud input changed by a 6-hour forecast revision, with a median case-mean difference of about 6 percentage points across 18 points and much larger changes at single points. Replay studies should report their availability rule, its direction of error and its sensitivity.

## Acknowledgments and Declarations

Funding: None.

Use of AI tools: AI-based assistants were used for software development, analysis support, drafting and editing. The author designed the study, reviewed all results and text, and takes full responsibility for the content.

Conflict of Interest: The author declares no conflicts of interest.

Author contributions (CRediT): Leonardo Bertolucci — Conceptualization, Methodology, Investigation, Data curation, Formal analysis, Software, Validation, Visualization, Writing – original draft, and Writing – review & editing.

## Open Research

Data Availability Statement. GFS data are distributed by NOAA (NOAA, n.d.). The pinned archive listings, index files, selected GRIB2 ranges and receipts, decoded node values, and a case table giving for every case the issue offset, the Policy A, B and C and fixed-delay selections and the archive timestamps of the required files are available at [DOI]. NOAA source data are in the public domain; the derived data are licensed CC BY 4.0.

Software Availability Statement. The replay code, the analysis and figure scripts for this article, pinned dependency lists and offline reproduction instructions are available at [DOI] under the MIT License.

## References

Amazon Web Services. (n.d.). Working with object metadata. Amazon S3 User Guide. Retrieved December 9, 2026, from https://docs.aws.amazon.com/AmazonS3/latest/userguide/UsingMetadata.html

Ansari, S., Del Greco, S., Kearns, E., Brown, O., Wilkins, S., Ramamurthy, M., Weber, J., May, R., Sundwall, J., Layton, J., Gold, A., Pasch, A., & Lakshmanan, V. (2018). Unlocking the potential of NEXRAD data through NOAA's Big Data Partnership. Bulletin of the American Meteorological Society, 99(1), 189–204. https://doi.org/10.1175/BAMS-D-16-0021.1

Blaylock, B. K. (2026). Herbie: Retrieve numerical weather prediction model data (Version 2026.11.0) [Software]. Zenodo. https://doi.org/10.5281/zenodo.24708740

Case, N. A., MacDonald, E. A., & Viereck, R. (2016). Using citizen science reports to define the equatorial extent of auroral visibility. Space Weather, 14(3), 198–209. https://doi.org/10.1002/2015SW001320

Croushore, D., & Stark, T. (2001). A real-time data set for macroeconomists. Journal of Econometrics, 105(1), 111–130. https://doi.org/10.1016/S0304-4076(01)00072-0

European Centre for Medium-Range Weather Forecasts. (n.d.). Dissemination schedule. ECMWF Confluence Wiki. Retrieved December 9, 2026, from https://confluence.ecmwf.int/display/DAC/Dissemination+schedule

Glahn, H. R., & Lowry, D. A. (1972). The use of model output statistics (MOS) in objective weather forecasting. Journal of Applied Meteorology, 11(8), 1203–1211. https://doi.org/10.1175/1520-0450(1972)011<1203:TUOMOS>2.0.CO;2

Griffiths, D., Foley, M., Ioannou, I., & Leeuwenburg, T. (2019). Flip-Flop Index: Quantifying revision stability for fixed-event forecasts. Meteorological Applications, 26(1), 30–35. https://doi.org/10.1002/met.1732

Hamill, T. M., Bates, G. T., Whitaker, J. S., Murray, D. R., Fiorino, M., Galarneau, T. J., Jr., Zhu, Y., & Lapenta, W. (2013). NOAA's second-generation global medium-range ensemble reforecast dataset. Bulletin of the American Meteorological Society, 94(10), 1553–1565. https://doi.org/10.1175/BAMS-D-12-00014.1

Hamill, T. M., Whitaker, J. S., & Wei, X. (2004). Ensemble reforecasting: Improving medium-range forecast skill using retrospective forecasts. Monthly Weather Review, 132(6), 1434–1447. https://doi.org/10.1175/1520-0493(2004)132<1434:ERIMFS>2.0.CO;2

Hoffman, R. N., & Kalnay, E. (1983). Lagged average forecasting, an alternative to Monte Carlo forecasting. Tellus A: Dynamic Meteorology and Oceanography, 35(2), 100–118. https://doi.org/10.3402/tellusa.v35i2.11425

Kapoor, S., & Narayanan, A. (2023). Leakage and the reproducibility crisis in machine-learning-based science. Patterns, 4(9), 100804. https://doi.org/10.1016/j.patter.2023.100804

Kaufman, S., Rosset, S., Perlich, C., & Stitelman, O. (2012). Leakage in data mining: Formulation, detection, and avoidance. ACM Transactions on Knowledge Discovery from Data, 6(4), 1–21. https://doi.org/10.1145/2382577.2382579

MacDonald, E. A., Case, N. A., Clayton, J. H., Hall, M. K., Heavner, M., Lalone, N., Patel, K. G., & Tapia, A. (2015). Aurorasaurus: A citizen science platform for viewing and reporting the aurora. Space Weather, 13(9), 548–559. https://doi.org/10.1002/2015SW001214

National Centers for Environmental Prediction. (n.d.). NOMADS information. Retrieved December 9, 2026, from https://nomads.ncep.noaa.gov/info.php?page=help

National Oceanic and Atmospheric Administration. (n.d.). NOAA Global Forecast System (GFS) [Data set]. Registry of Open Data on AWS. Retrieved December 9, 2026, from https://registry.opendata.aws/noaa-gfs-bdp-pds/

National Weather Service. (2020). Service Change Notice 20-74: Notification of timing changes of all model data onto NCEP web services: Effective September 23, 2020. https://www.weather.gov/media/notification/pdf2/scn20-74model_timing_ncep.pdf

National Weather Service. (2024). Service Change Notice 24-65 updated: Upgrade NCEP Global Forecast System to v16.3.16: Effective July 2, 2024. https://www.weather.gov/media/notification/pdf_2023_24/scn24-65_gfs_v16.3.16_wdqms_aaa.pdf

National Weather Service. (2025). Public Information Statement 25-23: Soliciting comments through May 14, 2025 on the proposed upgrade of the Global Forecast System (GFS) to version 16.4.0. https://www.weather.gov/media/notification/pdf_2025/pns25-23_Comments_GFSv16.4.0.pdf

NCEP Central Operations. (n.d.-a). Current status of NCEP model production. Retrieved December 9, 2026, from https://www.nco.ncep.noaa.gov/pmb/nwprod/prodstat/

NCEP Central Operations. (n.d.-b). Inventory of file gfs.t00z.pgrb2.0p25.f003. Retrieved December 9, 2026, from https://www.nco.ncep.noaa.gov/pmb/products/gfs/gfs.t00z.pgrb2.0p25.f003.shtml

Rasp, S., Hoyer, S., Merose, A., Langmore, I., Battaglia, P., Russell, T., Sanchez-Gonzalez, A., Yang, V., Carver, R., Agrawal, S., Chantry, M., Ben Bouallegue, Z., Dueben, P., Bromberg, C., Sisk, J., Barrington, L., Bell, A., & Sha, F. (2024). WeatherBench 2: A benchmark for the next generation of data-driven global weather models. Journal of Advances in Modeling Earth Systems, 16(6), e2023MS004019. https://doi.org/10.1029/2023MS004019

Stark, T., & Croushore, D. (2002). Forecasting with a real-time data set for macroeconomists. Journal of Macroeconomics, 24(4), 507–531. https://doi.org/10.1016/S0164-0704(02)00062-9

WeatherBench-X Contributors. (n.d.). Handle forecast latency. WeatherBench-X Documentation. Retrieved December 9, 2026, from https://weatherbench-x.readthedocs.io/en/latest/how_to/forecast_latency.html

Zsoter, E., Buizza, R., & Richardson, D. (2009). "Jumpiness" of the ECMWF and Met Office EPS control and ensemble-mean forecasts. Monthly Weather Review, 137(11), 3823–3836. https://doi.org/10.1175/2009MWR2960.1

![Figure 1](figures/figure_1_delay_curve.png)

**Figure 1.** Fixed-delay cycle selections that differ from Policy B, the archive-timestamp gate, for the same 1,920 target–lead cases at every delay. (a) Share of cases at delays from 150 to 300 minutes in 5-minute steps, split into switches to a newer cycle than Policy B (red) and to an older cycle (blue); the shaded band marks the minimum, and asterisks mark delays reported as switch rates only because their selected cycles were not decoded. The steps arise because issue offsets fall on a 30-minute grid. (b) The same share by issue offset for the 180-, 210- and 240-minute delays (solid, newer; hatched, older), with 96 or 192 cases per offset.

![Figure 2](figures/figure_2_timestamps.png)

**Figure 2.** Archive timestamps relative to cycle initialization. (a) LastModified minus initialization for the 1,728 required GRIB files in 1-minute bins, with the 180-, 210- and 240-minute delays, the 215-minute best match for uniformly spread issue times, and the issue offsets sampled by the panel (triangles). (b) Latest required-file timestamp of each of the 192 cycles by cycle hour; the three cycles with files later than 240 minutes are labeled. Timestamps describe current archive objects, not historical delivery.

![Figure 3](figures/figure_3_cloud_differences.png)

**Figure 3.** Total-cloud revisions where the 180-, 210- and 240-minute delays switch cycles. (a) Cumulative distribution of case-mean absolute differences per distinct comparison (194, 184 and 14), each counted once however many leads select it; case means weight the 18 nodes equally within each hourly member and the members equally; the dashed line marks 10 percentage points. (b) Share of node-and-member values at or above each difference. (c) Number of distinct comparisons at or above each threshold for the whole panel and for each half of the cycle blocks.
