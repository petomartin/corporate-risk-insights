"""Fixed benchmark estimators; optional models import their own dependencies."""

from sklearn.dummy import DummyClassifier
from sklearn.feature_selection import VarianceThreshold
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from src.preprocessing import SEED


def create_model(name, checkpoint, device):
    if name == "dummy":
        estimator = DummyClassifier(strategy="prior")
    elif name == "logistic":
        estimator = make_pipeline(
            StandardScaler(),
            LogisticRegression(max_iter=1000, class_weight="balanced", random_state=SEED),
        )
    elif name == "lightgbm":
        from lightgbm import LGBMClassifier

        estimator = LGBMClassifier(
            n_estimators=300, learning_rate=0.05, num_leaves=31,
            class_weight="balanced", random_state=SEED, n_jobs=2, verbosity=-1,
        )
    elif name == "xgboost":
        from xgboost import XGBClassifier

        estimator = XGBClassifier(
            n_estimators=300, learning_rate=0.05, max_depth=4,
            min_child_weight=1, subsample=1.0, colsample_bytree=1.0,
            reg_lambda=1.0, objective="binary:logistic",
            eval_metric="logloss", tree_method="hist",
            random_state=SEED, n_jobs=2,
        )
    elif name == "ebm":
        from interpret.glassbox import ExplainableBoostingClassifier

        estimator = ExplainableBoostingClassifier(
            interactions=3, outer_bags=8, max_rounds=2000, random_state=SEED, n_jobs=2,
        )
    elif name == "tabpfn":
        from tabpfn import TabPFNClassifier

        estimator = TabPFNClassifier(
            model_path=checkpoint, device=device, n_estimators=1, random_state=SEED,
            n_jobs=1,
        )
    else:
        raise ValueError(f"Unknown model: {name}")

    return make_pipeline(
        SimpleImputer(strategy="median", keep_empty_features=True).set_output(transform="pandas"),
        VarianceThreshold().set_output(transform="pandas"),
        estimator,
    )
