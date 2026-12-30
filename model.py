"""預測模型：autoresearch 唯一可以修改的檔案。"""
from sklearn.compose import make_column_transformer
from sklearn.impute import KNNImputer, SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


def build_model():
    """教育程度改為 one-hot；移除舒張壓、BMI、心率；其餘標準化 + KNN 補值；L2 logistic regression（C=0.01）。"""
    edu = make_pipeline(SimpleImputer(strategy="most_frequent"), OneHotEncoder(handle_unknown="ignore"))
    num = make_pipeline(StandardScaler(), KNNImputer(n_neighbors=25))
    prep = make_column_transformer((edu, ["education"]), ("drop", ["diaBP", "BMI", "heartRate"]), remainder=num)
    return make_pipeline(prep, LogisticRegression(C=0.01, max_iter=2000))
