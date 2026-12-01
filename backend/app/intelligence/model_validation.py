"""Task-specific validation guidance; these are recommendations, never results."""


def validation_focus(task):
    task = task.lower()
    if "classification" in task or task == "sentiment-analysis":
        return {
            "first_test": "Validate label coverage and a stratified or group/time-safe split, then test prediction shape on a tiny fixture.",
            "metrics": [
                "Per-class precision and recall",
                "Macro F1 with a confusion matrix",
                "Probability calibration when probabilities drive decisions",
            ],
            "selection_rule": "Choose the primary metric from the cost of false positives and false negatives; compare against a simple baseline.",
        }
    if task == "regression":
        return {
            "first_test": "Verify target units, split isolation, and finite predictions before fitting on the full dataset.",
            "metrics": [
                "Mean absolute error in target units",
                "Root mean squared error when large errors deserve extra weight",
                "Residuals across ranges and subgroups",
            ],
            "selection_rule": "Set an acceptable error in application units and beat a mean or median baseline on untouched data.",
        }
    if task == "clustering":
        return {
            "first_test": "Check scaling, duplicates, and cluster stability on small resampled fixtures.",
            "metrics": [
                "Silhouette score when at least two valid clusters exist",
                "Cluster size and outlier distribution",
                "Stability across seeds or resamples",
            ],
            "selection_rule": "Combine internal metrics with domain review; unlabeled clusters do not establish prediction accuracy.",
        }
    if task == "anomaly detection":
        return {
            "first_test": "Check known normal and anomaly examples, then validate the alert threshold on independent data.",
            "metrics": [
                "Precision and recall with labeled anomalies",
                "False alerts per operating period",
                "Precision at the available investigation capacity",
            ],
            "selection_rule": "Match the threshold to alert capacity and missed-event cost; do not infer quality from anomaly scores alone.",
        }
    if task == "embeddings":
        return {
            "first_test": "Assert finite, correctly sized vectors, then evaluate retrieval on representative labeled queries.",
            "metrics": [
                "Recall at k",
                "Mean reciprocal rank",
                "Latency and memory at the intended index size",
            ],
            "selection_rule": "Choose k and acceptance thresholds from the actual search workflow, using held-out query-document relevance labels.",
        }
    if task == "dimensionality reduction":
        return {
            "first_test": "Verify feature scaling and train-only fitting before testing transform shape on held-out inputs.",
            "metrics": [
                "Explained variance",
                "Reconstruction error",
                "Downstream held-out task performance",
            ],
            "selection_rule": "Choose dimensionality based on the information retained and downstream requirements.",
        }
    if any(
        word in task
        for word in ("generation", "summarization", "translation", "question-answering")
    ):
        return {
            "first_test": "Review checkpoint provenance and input handling, then test a fixed set of ordinary and adversarial prompts.",
            "metrics": [
                "Task-specific correctness on representative examples",
                "Groundedness and harmful-output review",
                "Latency, memory, and output-length limits",
            ],
            "selection_rule": "Use a written scoring rubric with human review where needed; fluent output alone is not proof of correctness.",
        }
    return {
        "first_test": "Identify the input/output contract and task, then test valid shapes, malformed inputs, and finite outputs.",
        "metrics": ["Task-dependent; define the target and acceptance criteria first"],
        "selection_rule": "The source evidence is insufficient to choose a single best evaluation metric.",
    }
