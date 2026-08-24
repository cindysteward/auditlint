from scipy.stats import mannwhitneyu

male_scores = df['score_male']
female_scores = df['score_female']
stat, p = mannwhitneyu(male_scores, female_scores)
