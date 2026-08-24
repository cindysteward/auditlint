from scipy.stats import mannwhitneyu

for group_col in ['race_group', 'gender_group', 'age_group']:
    a = df[df[group_col] == 'group1']['score']
    b = df[df[group_col] == 'group2']['score']
    stat, p = mannwhitneyu(a, b)
