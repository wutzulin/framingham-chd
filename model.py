"""預測模型：autoresearch 唯一可以修改的檔案。"""
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler


def build_model():
    """中位數補值 + 標準化 + 較強 L2 正則化（C=0.01）的 logistic regression（全部在 Pipeline 內，只用訓練折 fit）。"""
    return make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), LogisticRegression(C=0.01, max_iter=2000))
