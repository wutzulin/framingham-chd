"""預測模型：autoresearch 唯一可以修改的檔案。"""
from sklearn.compose import make_column_transformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, PolynomialFeatures, StandardScaler


def build_model():
    """教育程度改為 one-hot；五個主要變項加入兩兩交互作用；其餘中位數補值 + 標準化；L2 logistic regression（C=0.01）。"""
    edu = make_pipeline(SimpleImputer(strategy="most_frequent"), OneHotEncoder(handle_unknown="ignore"))
    num = make_pipeline(SimpleImputer(strategy="median"), StandardScaler())
    inter = make_pipeline(SimpleImputer(strategy="median"), StandardScaler(),
                          PolynomialFeatures(degree=2, interaction_only=True, include_bias=False), StandardScaler())
    core = ["age", "male", "sysBP", "cigsPerDay", "glucose"]
    prep = make_column_transformer((edu, ["education"]), (inter, core), remainder=num)
    return make_pipeline(prep, LogisticRegression(C=0.01, max_iter=2000))
