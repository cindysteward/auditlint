from scipy.stats import mannwhitneyu

group_a = df.query("group == 'A'")['score']
group_b = df.query("group == 'B'")['score']
stat, p = mannwhitneyu(group_a, group_b)
