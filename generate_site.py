import pandas as pd
from pathlib import Path
import html
import re

# ====== 入力ファイル（同じフォルダに置く）======
INPUT = Path("data") / "AI for Science「チャレンジ型」公募に向けたアンケート調査　　　　　(1-261).xlsx"

# ====== 出力先 ======
OUTDIR = Path("site")
SURVEY_DIR = OUTDIR / "survey"

# ====== 公開先URL（あなたのPages URLに合わせる）======
BASE = "https://ai4s--matching.pages.dev/survey/"  # 必要ならここだけ変える

def esc(x):
    return html.escape("" if pd.isna(x) else str(x))

def safe_id(x):
    return re.sub(r"[^\w\-]", "", str(x))

def is_empty(x) -> bool:
    if pd.isna(x):
        return True
    if isinstance(x, str) and x.strip() == "":
        return True
    return False

def norm(x) -> str:
    """role判定用：空白差・改行差を吸収（完全一致の前に正規化）"""
    if pd.isna(x):
        return ""
    s = str(x)
    s = s.replace("\r\n", "\n").replace("\r", "\n")
    s = re.sub(r"[ \t\u3000]+", " ", s)   # 全角/半角スペースを1個に
    s = re.sub(r"\n+", "\n", s).strip()
    return s

# ====== Excelを読む（idはdfに追加しない＝列ズレ防止）======
df = pd.read_excel(INPUT)

# ====== Excel列位置（0-based）=====
# 必ず先頭表示：H(名前), D(メール)
A = 0
D = 3
H = 7
I = 8
AM = 38
V = 21

# 表示対象：先頭 [H, D] + I〜AM（ただし空欄は表示しない）
selected_idx = [H, D] + list(range(I, AM + 1))

# ====== role判定（V列の文言一致）=====
AI_TEXT = "AIそのものやAIの高度化を研究している/I conduct research on AI itself or on the advancement of AI technologies."

def role_from_v(x):
    return "AI_researcher" if norm(x) == norm(AI_TEXT) else "Domain_researcher"

# ====== url_list.csv 用（name=H, email=D, affiliationは必要ならIなどに変更可）=====
name_idx = H
email_idx = D
aff_idx = I  # 既存のままI列を入れておく（不要なら削除OK）

# ====== id列（R0001...）を別途作成（dfには追加しない）=====
ids = [f"R{i:04d}" for i in range(1, len(df) + 1)]

# ====== 出力フォルダ作成 ======
SURVEY_DIR.mkdir(parents=True, exist_ok=True)

# ====== 1人1ページ生成（空欄項目は表示しない / 一覧リンクなし）=====
for rid, (_, row) in zip(ids, df.iterrows()):
    rid_safe = safe_id(rid)
    page_dir = SURVEY_DIR / rid_safe
    page_dir.mkdir(parents=True, exist_ok=True)

    rows_html = ""
    for idx in selected_idx:
        col = df.columns[idx]
        val = row.iloc[idx]

        # I〜AMは空欄なら非表示、H/Dは空欄でも行自体は出したいならここを調整
        if idx in range(I, AM + 1) and is_empty(val):
            continue

        # H(名前) と D(メール) も空欄なら消したい場合は次の2行を有効化
        # if idx in (H, D) and is_empty(val):
        #     continue

        rows_html += f"<tr><th>{esc(col)}</th><td>{esc(val)}</td></tr>\n"

    if rows_html.strip() == "":
        rows_html = '<tr><th>Message</th><td>表示できる回答がありません（指定列がすべて空欄）</td></tr>'

    html_doc = f"""<!doctype html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="robots" content="noindex,nofollow">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{rid_safe}</title>
<style>
body{{font-family:system-ui,sans-serif;max-width:1100px;margin:40px auto;padding:0 16px}}
table{{border-collapse:collapse;width:100%;font-size:14px}}
th,td{{border:1px solid #ddd;padding:10px;vertical-align:top}}
th{{background:#f5f5f5;width:360px;text-align:left}}
td{{white-space:pre-wrap;word-break:break-word}}
</style>
</head>
<body>
<table>
{rows_html}
</table>
</body>
</html>
"""
    (page_dir / "index.html").write_text(html_doc, encoding="utf-8")

# ====== ルート index.html（一覧リンクを作らない＝辿れないようにする）=====
OUTDIR.mkdir(parents=True, exist_ok=True)
(OUTDIR / "index.html").write_text(
    """<!doctype html><html lang="ja"><head>
<meta charset="utf-8">
<meta name="robots" content="noindex,nofollow">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Survey</title>
<style>body{font-family:system-ui,sans-serif;max-width:900px;margin:40px auto;padding:0 16px}</style>
</head><body>
<h1>Survey</h1>
<p>このサイトは個別URLから閲覧してください。</p>
</body></html>""",
    encoding="utf-8"
)

# ====== url_list.csv 生成（roleはV列で判定）=====
url_df = pd.DataFrame({
    "id": ids,
    "name": df.iloc[:, name_idx].astype(str),
    "email": df.iloc[:, email_idx].astype(str),
    "affiliation": df.iloc[:, aff_idx].astype(str),
    "role": df.iloc[:, V].apply(role_from_v),
})
url_df["url"] = BASE + url_df["id"].apply(safe_id) + "/"
url_df.to_csv(OUTDIR / "url_list.csv", index=False, encoding="utf-8-sig")

print("✅ 生成完了")
print(" - 個別ページ例:", (SURVEY_DIR / "R0001" / "index.html").resolve())
print(" - url_list:", (OUTDIR / "url_list.csv").resolve())
print(" - 表示: H(名前),D(メール) を先頭 + I〜AM（空欄は非表示）")
print(" - role: V列が指定文言と一致→AI_researcher / それ以外→Domain_researcher")