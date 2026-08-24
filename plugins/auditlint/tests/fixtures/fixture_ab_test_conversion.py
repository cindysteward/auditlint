from scipy.stats import wilcoxon

variant_a = df[df['cohort'] == 'control']['conversion_rate']
variant_b = df[df['cohort'] == 'treatment']['conversion_rate']
stat, p = wilcoxon(variant_a, variant_b)
