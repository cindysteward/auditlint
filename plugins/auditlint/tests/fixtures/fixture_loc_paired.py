from scipy.stats import mannwhitneyu

group_a = df.loc[:, 'score_male']
group_b = df.loc[:, 'score_female']
stat, p = mannwhitneyu(group_a, group_b)
