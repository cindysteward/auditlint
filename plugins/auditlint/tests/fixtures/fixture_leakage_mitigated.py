from sklearn.covariance import LedoitWolf
from sklearn.model_selection import LeaveOneOut

model = LedoitWolf()
model.fit(train_features)
distances = model.score(test_features)
