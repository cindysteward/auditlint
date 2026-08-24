# Paired and independently sampled comparison checklist

A checklist for reviewing a comparison between two conditions. Applies for exmaple to clinical trials, product experiments, a model version comparison, or a demographic comparison, or similar.

## Test selection

State explicitly whether the two conditions being compared are matched observations, the same unit measured twice or units deliberately paired on a shared characteristic, or two separately sampled groups. A matched design calls for a paired test: paired t-test, Wilcoxon signed-rank, McNemar for binary outcomes. Two separately sampled groups call for an independent-samples test: independent t-test, Mann-Whitney U, chi-square.

An independent-samples test applied to matched data discards the correlation between the pairs and produces a conservative test. A significant result found this way stands. A null result does not, since the test lacked the power the matched design was meant to provide.

A paired test applied to two separately sampled groups assumes a row-by-row correspondence between them. State what established that correspondence. Absent an explicit matching step, the two groups should be compared as independent samples.

## Confound control

List every characteristic that differs between the two conditions being compared, beyond the one under study. A comparison intended to isolate one factor is compromised by any other systematic difference between the groups, such as a different collection period, a different measurement instrument, or a different population beyond the intended contrast.

## Multiple comparisons

Count every hypothesis test that will be reported or interpreted together, including a test repeated once per subgroup, metric, or attribute. State the correction applied across that family: Benjamini-Hochberg for false discovery rate, Holm or Bonferroni for family-wise error. Reporting a family of tests without correction inflates the probability that at least one reaches significance by chance.

## Effect size and interval

Report an effect size or confidence interval alongside every significance claim. A p-value indicates whether an effect was detected, not its size, and a small effect can reach significance with a large enough sample.

## Estimation and evaluation separation

Where a score, threshold, or distance is estimated from a sample, state what data it is later evaluated against. An estimate evaluated on the same sample it was fit on understates the variability the estimate would show on new data. State the held-out split, cross-validation scheme, or leave-one-out procedure used to separate the two.

## Claim language

State whether the comparison design supports a causal claim, a controlled intervention, or only an associative one, an observational comparison. Match the language of any conclusion to the design: causal verbs for an intervention, associative language for an observation. A breakdown across two or more attributes reported as a count should be described as a count, not as a tested difference, unless a test was run against that specific breakdown.