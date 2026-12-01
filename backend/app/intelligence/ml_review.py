import ast
import json

MAX_FILE_BYTES = 2_000_000
MAX_TEXT_BYTES = 50_000_000
MODEL_FAMILIES = {
    "RandomForestClassifier": (
        "classification",
        "Structured-data classification, such as categorizing records",
    ),
    "RandomForestRegressor": (
        "regression",
        "Predicting continuous values from structured features",
    ),
    "LogisticRegression": (
        "classification",
        "Interpretable baseline for categorical outcomes",
    ),
    "LinearRegression": (
        "regression",
        "Continuous-value prediction with a linear baseline",
    ),
    "Ridge": ("regression", "Regularized linear prediction on numeric features"),
    "Lasso": ("regression", "Sparse linear prediction and feature selection"),
    "SVC": ("classification", "Classification on scaled feature vectors"),
    "SVR": ("regression", "Regression on scaled feature vectors"),
    "DecisionTreeClassifier": (
        "classification",
        "Rule-based classification on structured features",
    ),
    "DecisionTreeRegressor": ("regression", "Rule-based continuous-value prediction"),
    "GradientBoostingClassifier": (
        "classification",
        "Boosted classification on structured features",
    ),
    "GradientBoostingRegressor": ("regression", "Boosted continuous-value prediction"),
    "XGBClassifier": (
        "classification",
        "Gradient-boosted classification on tabular data",
    ),
    "XGBRegressor": ("regression", "Gradient-boosted regression on tabular data"),
    "LGBMClassifier": (
        "classification",
        "Gradient-boosted classification on tabular data",
    ),
    "LGBMRegressor": ("regression", "Gradient-boosted regression on tabular data"),
    "CatBoostClassifier": (
        "classification",
        "Classification with numeric and categorical features",
    ),
    "CatBoostRegressor": (
        "regression",
        "Regression with numeric and categorical features",
    ),
    "KMeans": ("clustering", "Exploratory grouping of similar feature vectors"),
    "DBSCAN": (
        "clustering",
        "Density-based grouping and exploratory outlier discovery",
    ),
    "IsolationForest": (
        "anomaly detection",
        "Ranking unusual records for investigation",
    ),
    "PCA": (
        "dimensionality reduction",
        "Feature compression or exploratory visualization",
    ),
    "SentenceTransformer": (
        "embeddings",
        "Semantic retrieval or similarity after task-specific validation",
    ),
    "AutoModelForSequenceClassification": (
        "text classification",
        "Categorizing text with a task-trained checkpoint",
    ),
    "AutoModelForCausalLM": (
        "text generation",
        "Text generation with content and factuality evaluation",
    ),
    "AutoModelForSeq2SeqLM": (
        "sequence generation",
        "Text-to-text tasks supported by the selected checkpoint",
    ),
}
ML_ROOTS = {
    "sklearn",
    "xgboost",
    "lightgbm",
    "catboost",
    "torch",
    "tensorflow",
    "keras",
    "transformers",
    "sentence_transformers",
}
ARTIFACT_SUFFIXES = {
    ".pkl",
    ".pickle",
    ".joblib",
    ".pt",
    ".pth",
    ".onnx",
    ".h5",
    ".keras",
    ".safetensors",
}


def qualified_name(node, aliases):
    if isinstance(node, ast.Name):
        return aliases.get(node.id, node.id)
    if isinstance(node, ast.Attribute):
        return f"{qualified_name(node.value, aliases)}.{node.attr}"
    return ""


def finding(code, severity, message, path=None, line=None, certainty="review"):
    return {
        "code": code,
        "severity": severity,
        "message": message,
        "path": path,
        "line": line,
        "certainty": certainty,
    }


def source_units(path, relative):
    text = path.read_text(encoding="utf-8-sig")
    if path.suffix.lower() != ".ipynb":
        return [(relative, text)]
    notebook = json.loads(text)
    if not isinstance(notebook, dict) or not isinstance(notebook.get("cells"), list):
        raise TypeError("Invalid notebook structure")
    units = []
    for index, cell in enumerate(notebook["cells"], start=1):
        if not isinstance(cell, dict):
            raise TypeError("Invalid notebook cell")
        if cell.get("cell_type") != "code":
            continue
        source = cell.get("source", "")
        if isinstance(source, list) and all(isinstance(line, str) for line in source):
            source = "".join(source)
        if not isinstance(source, str):
            raise TypeError("Invalid notebook source")
        units.append((f"{relative}#cell-{index}", source))
    return units


def inspect_unit(path, source, aliases=None):
    findings, models, signals = [], [], []
    if any(line.lstrip().startswith(("%", "!")) for line in source.splitlines()):
        return (
            [],
            [
                finding(
                    "notebook_magic",
                    "medium",
                    "Notebook shell commands or magics require manual review; this cell was not parsed.",
                    path,
                )
            ],
            [],
            False,
        )
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError) as exc:
        return (
            [],
            [
                finding(
                    "syntax_error",
                    "high",
                    "Python source cannot be parsed. Fix syntax before running tests.",
                    path,
                    getattr(exc, "lineno", None),
                    "confirmed",
                )
            ],
            [],
            False,
        )
    aliases = {} if aliases is None else aliases
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for item in node.names:
                aliases[item.asname or item.name.split(".")[0]] = (
                    item.name if item.asname else item.name.split(".")[0]
                )
        elif isinstance(node, ast.ImportFrom) and node.module:
            for item in node.names:
                aliases[item.asname or item.name] = f"{node.module}.{item.name}"
    imports = sorted(set(aliases.values()))
    ml_imports = [name for name in imports if name.split(".")[0] in ML_ROOTS]
    for name in ml_imports:
        signals.append({"kind": "ml_import", "path": path, "line": None, "name": name})
    for node in ast.walk(tree):
        if isinstance(node, (ast.Assign, ast.AnnAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            value = node.value
            if (
                isinstance(value, ast.Constant)
                and isinstance(value.value, str)
                and len(value.value) >= 8
            ):
                for target in targets:
                    if (
                        isinstance(target, ast.Name)
                        and any(
                            word in target.id.lower()
                            for word in (
                                "api_key",
                                "password",
                                "secret",
                                "access_token",
                            )
                        )
                        and value.value.lower()
                        not in {
                            "your_api_key",
                            "your_password",
                            "changeme",
                            "placeholder",
                        }
                    ):
                        findings.append(
                            finding(
                                "embedded_credential",
                                "high",
                                "A credential-like variable contains a literal. Review and rotate it if real; its value is omitted from this report.",
                                path,
                                node.lineno,
                            )
                        )
        if not isinstance(node, ast.Call):
            continue
        name = qualified_name(node.func, aliases)
        short = name.rsplit(".", 1)[-1]
        if short == "from_pretrained":
            name = name.rsplit(".", 1)[0]
            short = name.rsplit(".", 1)[-1]
        family = MODEL_FAMILIES.get(short) if name.split(".")[0] in ML_ROOTS else None
        if family:
            models.append(
                {
                    "name": short,
                    "framework": name.split(".")[0],
                    "task": family[0],
                    "applications": [family[1]],
                    "path": path,
                    "line": node.lineno,
                    "evidence": "Imported constructor call in source; fitted state is unknown",
                    "validation_needed": "Confirm the target, dataset, held-out metrics, and deployment constraints before choosing this model.",
                }
            )
        elif name in {
            "torch.nn.Sequential",
            "keras.Sequential",
            "tensorflow.keras.Sequential",
            "torch.nn.Linear",
            "keras.layers.Dense",
            "tensorflow.keras.layers.Dense",
        }:
            models.append(
                {
                    "name": short,
                    "framework": name.split(".")[0],
                    "task": "neural network component",
                    "applications": [
                        "Task depends on architecture, loss, inputs, and training data; not established by this component alone"
                    ],
                    "path": path,
                    "line": node.lineno,
                    "evidence": "Neural-network layer or container call",
                    "validation_needed": "Inspect the final output layer and loss, then validate on unseen data.",
                }
            )
        elif name == "transformers.pipeline":
            task_node = (
                node.args[0]
                if node.args
                else next(
                    (item.value for item in node.keywords if item.arg == "task"), None
                )
            )
            task = (
                task_node.value
                if isinstance(task_node, ast.Constant)
                and isinstance(task_node.value, str)
                else "unspecified pipeline"
            )
            allowed = {
                "text-classification",
                "sentiment-analysis",
                "text-generation",
                "summarization",
                "translation",
                "question-answering",
                "image-classification",
                "automatic-speech-recognition",
            }
            task = task if task in allowed else "unspecified pipeline"
            models.append(
                {
                    "name": "Transformers pipeline",
                    "framework": "transformers",
                    "task": task,
                    "applications": [
                        f"Explore {task} only after validating the checkpoint against representative inputs"
                    ],
                    "path": path,
                    "line": node.lineno,
                    "evidence": "Pipeline constructor in source",
                    "validation_needed": "Review checkpoint provenance, task metrics, harmful outputs, and licensing.",
                }
            )
        kind = None
        if short in {
            "train_test_split",
            "TimeSeriesSplit",
            "GroupKFold",
            "StratifiedKFold",
            "KFold",
        }:
            kind = "split"
        elif short in {"fit", "fit_transform", "train"}:
            kind = "training"
        elif short in {
            "accuracy_score",
            "f1_score",
            "roc_auc_score",
            "mean_squared_error",
            "mean_absolute_error",
            "classification_report",
            "evaluate",
            "score",
        }:
            kind = "evaluation"
        elif short in {"predict", "predict_proba", "forward", "generate"}:
            kind = "inference"
        elif short in {"manual_seed", "seed", "set_seed", "set_random_seed"}:
            kind = "seed"
        if kind:
            signals.append(
                {"kind": kind, "path": path, "line": node.lineno, "name": short}
            )
        if any(item.arg == "random_state" for item in node.keywords):
            signals.append(
                {
                    "kind": "seed",
                    "path": path,
                    "line": node.lineno,
                    "name": "random_state",
                }
            )
        if name in {
            "eval",
            "exec",
            "os.system",
            "os.popen",
            "pickle.load",
            "pickle.loads",
            "joblib.load",
            "torch.load",
        }:
            findings.append(
                finding(
                    "unsafe_execution_or_loading",
                    "high",
                    f"Review {name}: executing input or loading untrusted model artifacts can run code. Verify provenance and isolation.",
                    path,
                    node.lineno,
                )
            )
        if name.startswith("subprocess.") and any(
            item.arg == "shell"
            and isinstance(item.value, ast.Constant)
            and item.value.value is True
            for item in node.keywords
        ):
            findings.append(
                finding(
                    "shell_true",
                    "high",
                    "Subprocess uses shell=True. Check input handling before executing the project.",
                    path,
                    node.lineno,
                )
            )
        if kind == "evaluation" and any(
            isinstance(arg, ast.Name) and "train" in arg.id.lower() for arg in node.args
        ):
            findings.append(
                finding(
                    "training_metric",
                    "medium",
                    "An evaluation argument is named as training data. Confirm that reported performance also uses untouched held-out data.",
                    path,
                    node.lineno,
                )
            )
    return models, findings, signals, True


def review_ml_sources(root, files):
    models, findings, signals, artifacts, skipped = [], [], [], [], []
    total_bytes = 0
    parsed = 0
    for path in files:
        relative = path.relative_to(root).as_posix()
        suffix = path.suffix.lower()
        if suffix in ARTIFACT_SUFFIXES:
            artifacts.append(
                {
                    "path": relative,
                    "format": suffix,
                    "bytes": path.stat().st_size,
                    "inspection": "Inventory only; artifact was not deserialized or executed",
                }
            )
        if suffix not in {".py", ".ipynb"}:
            continue
        size = path.stat().st_size
        if size > MAX_FILE_BYTES:
            skipped.append(
                {"path": relative, "reason": "Source exceeds 2 MB parsing limit"}
            )
            continue
        total_bytes += size
        if total_bytes > MAX_TEXT_BYTES:
            raise ValueError("Source review exceeds the 50 MB text limit")
        try:
            units = source_units(path, relative)
        except UnicodeError, OSError, ValueError, TypeError:
            findings.append(
                finding(
                    "unreadable_source",
                    "medium",
                    "Source or notebook could not be decoded; review manually.",
                    relative,
                )
            )
            skipped.append({"path": relative, "reason": "Unreadable or invalid source"})
            continue
        aliases = {}
        for location, source in units:
            detected, issues, observed, valid = inspect_unit(location, source, aliases)
            models.extend(detected)
            findings.extend(issues)
            signals.extend(observed)
            parsed += int(valid)
            if not valid:
                skipped.append({"path": location, "reason": "Not fully parsed"})
    return {
        "models": models,
        "findings": findings,
        "signals": signals,
        "artifacts": artifacts,
        "skipped": skipped,
        "parsed_units": parsed,
    }
