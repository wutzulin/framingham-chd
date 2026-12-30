"""預測模型：autoresearch 唯一可以修改的檔案。"""
import numpy as np
from sklearn.compose import make_column_transformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler

SKEWED = ["glucose", "totChol", "sysBP", "diaBP", "BMI", "heartRate"]


def build_model():
    """偏態的連續變項先取對數，再標準化 + logistic regression。"""
    log = make_pipeline(SimpleImputer(strategy="median"), FunctionTransformer(np.log))
    prep = make_column_transformer((log, SKEWED), remainder=SimpleImputer(strategy="median"))
    return make_pipeline(prep, StandardScaler(), LogisticRegression(max_iter=2000))
