from scipy.stats import mannwhitneyu

def run_test(attr):
    a = df[df[attr] == 'group1']['score']
    b = df[df[attr] == 'group2']['score']
    return mannwhitneyu(a, b)

for attr in ['race_group', 'gender_group', 'age_group']:
    run_test(attr)
