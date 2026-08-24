from sklearn.linear_model import LogisticRegression

clf = LogisticRegression()
clf.fit(interaction_features)
clf.score(interaction_features)
