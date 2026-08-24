from scipy.stats import mannwhitneyu

group_a = df[df['group'] == 'A']['score']
group_b = df[df['group'] == 'B']['score']
stat, p = mannwhitneyu(group_a, group_b)
