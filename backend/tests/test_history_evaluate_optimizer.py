from backend.app.history.evaluate_optimizer import (
    evaluate_repository,
)


def test_optimizer_evaluation_structure(monkeypatch):
    class Predictor:
        def predict(self, repository, test_id):
            return 0.9 if test_id == "a" else 0.1

    def fake_train(repository, training):
        return Predictor(), Predictor()

    monkeypatch.setattr(
        "backend.app.history.evaluate_optimizer.train_model",
        fake_train,
    )

    training = [
        ("train", "a", 1, "2026-01-01", 5.0),
        ("train", "b", 0, "2026-01-01", 5.0),
    ]

    validation = [
        ("run1", "a", 1, "2026-02-01", 5.0),
        ("run1", "b", 0, "2026-02-01", 5.0),
    ]

    result = evaluate_repository(
        "repo",
        training,
        validation,
        (0.5,),
    )

    ml = result["results"]["ml"]["0.5"]

    assert ml["selected_tests"] == 1
    assert ml["detected_failures"] == 1
    assert ml["failure_recall"] == 1.0
    assert ml["estimated_runtime_reduction"] == 0.5
