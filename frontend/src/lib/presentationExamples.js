export const exampleSource = `from sklearn.datasets import load_iris
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score

def train_and_evaluate():
    features, labels = load_iris(return_X_y=True)
    train_x, test_x, train_y, test_y = train_test_split(
        features, labels, test_size=0.25, random_state=42, stratify=labels
    )
    model = LogisticRegression(max_iter=200, random_state=42)
    model.fit(train_x, train_y)
    predictions = model.predict(test_x)
    return model, accuracy_score(test_y, predictions)

def test_model_output():
    model, accuracy = train_and_evaluate()
    assert model.classes_.shape == (3,)
    assert 0 <= accuracy <= 1
`;

export const exampleCandidates = [
  { test_id: "demo/test_login", risk_score: 0.9, estimated_duration: 10 },
  { test_id: "demo/test_checkout", risk_score: 0.8, estimated_duration: 20 },
  { test_id: "demo/test_profile", risk_score: 0.2, estimated_duration: 5 },
];
