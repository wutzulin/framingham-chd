"""預測模型：autoresearch 唯一可以修改的檔案。"""
from sklearn.compose import make_column_transformer
from sklearn.ensemble import HistGradientBoostingClassifier, VotingClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


def build_model():
    """L2 logistic regression（教育程度 one-hot）與淺層梯度提升樹的機率平均。"""
    edu = make_pipeline(SimpleImputer(strategy="most_frequent"), OneHotEncoder(handle_unknown="ignore"))
    num = make_pipeline(SimpleImputer(strategy="median"), StandardScaler())
    prep = make_column_transformer((edu, ["education"]), remainder=num)
    lr = make_pipeline(prep, LogisticRegression(C=0.01, max_iter=2000))
    gb = HistGradientBoostingClassifier(learning_rate=0.03, max_iter=120, max_leaf_nodes=4, min_samples_leaf=40,
                                        l2_regularization=5, early_stopping=False, random_state=0)
    return VotingClassifier([("lr", lr), ("gb", gb)], voting="soft")
