from scipy.stats import mannwhitneyu

male_col = 'score_male'
female_col = 'score_female'
group_a = df[male_col]
group_b = df[female_col]
stat, p = mannwhitneyu(group_a, group_b)
