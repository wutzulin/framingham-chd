"""預測模型：autoresearch 唯一可以修改的檔案。"""
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler


def build_model():
    """基準：中位數補值 + 標準化 + logistic regression（全部在 Pipeline 內，只用訓練折 fit）。"""
    return make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), LogisticRegression(max_iter=2000))
