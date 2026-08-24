from scipy.stats import mannwhitneyu

mask_a = df['group'] == 'A'
mask_b = df['group'] == 'B'
group_a = df[mask_a]['score']
group_b = df[mask_b]['score']
stat, p = mannwhitneyu(group_a, group_b)
