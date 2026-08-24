from scipy.stats import wilcoxon

male_scores = df['score_male']
female_scores = df['score_female']
stat, p = wilcoxon(male_scores, female_scores)
