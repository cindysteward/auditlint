from scipy.stats import ttest_ind

v1_latency = results['model_v1_latency_ms']
v2_latency = results['model_v2_latency_ms']
stat, p = ttest_ind(v1_latency, v2_latency)
