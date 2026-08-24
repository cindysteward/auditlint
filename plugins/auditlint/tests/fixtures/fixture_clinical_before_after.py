from scipy.stats import mannwhitneyu

before_bp = df['bp_baseline']
after_bp = df['bp_week12']
stat, p = mannwhitneyu(before_bp, after_bp)
