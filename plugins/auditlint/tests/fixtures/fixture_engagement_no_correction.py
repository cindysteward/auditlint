from scipy.stats import mannwhitneyu

for metric in ['session_length', 'click_rate', 'retention_day7']:
    control = df[df['arm'] == 'control'][metric]
    treatment = df[df['arm'] == 'treatment'][metric]
    stat, p = mannwhitneyu(control, treatment)
