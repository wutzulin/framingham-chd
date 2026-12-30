"""守門檢查：評分程式與資料沒被改，且 model.py 不讀檔、不碰 test set。通過時結束碼為 0。"""
import ast
import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).parent
LOCKED = {
    "evaluate.py": "16571da01f7ab92b6680529ff1960033fe4062d3b3411cc4576d574a80b8c280",
    "model_data/train.csv": "13d6cf68bc04cd1f9f3c5749b900ceded567a26d95f7adcd229b226de6c9ce9d",
}
ALLOWED = {"numpy", "sklearn", "pandas", "scipy"}
BANNED = {"open", "read_csv", "read_table", "Path", "loadtxt", "genfromtxt", "exec", "eval", "__import__"}


def check():
    bad = [f"{f} 被改動" for f, h in LOCKED.items() if hashlib.sha256((ROOT / f).read_bytes()).hexdigest() != h]
    if (ROOT / "outputs" / "test_result.json").exists():
        bad.append("test set 已經用過，不可再調模型")
    for n in ast.walk(ast.parse((ROOT / "model.py").read_text(encoding="utf-8"))):
        mods = [a.name for a in n.names] if isinstance(n, ast.Import) else [n.module or ""] if isinstance(n, ast.ImportFrom) else []
        bad += [f"model.py 匯入未允許的套件 {m}" for m in mods if m.split(".")[0] not in ALLOWED]
        name = n.id if isinstance(n, ast.Name) else n.attr if isinstance(n, ast.Attribute) else ""
        if name in BANNED:
            bad.append(f"model.py 使用禁止的 {name}")
        if isinstance(n, ast.Constant) and isinstance(n.value, str) and "test.csv" in n.value:
            bad.append("model.py 提到 test.csv")
    return bad


if __name__ == "__main__":
    problems = check()
    print("守門檢查通過" if not problems else "守門檢查失敗：" + "；".join(problems))
    sys.exit(bool(problems))
