from sklearn.covariance import LedoitWolf

model = LedoitWolf()
model.fit(features)
distances = model.score(features.copy())
