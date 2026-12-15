# 【一時・デバッグ】景気連動度 β の高い企業を Excel に出力する
# 使い方：profitability_roe_fade_payout_us_topix.ipynb を最後（9章のまとめ）まで実行したあと、
#         この内容をまとめの下の新しいセルに貼って実行する。出力後はセルを削除してよい。
# 企業名と GICS は、1章のデータ取得関数を同じ条件で呼び直して取る（キャッシュがあれば DB にはアクセスしない）。

OUT_XLSX = "beta_debug.xlsx"
TOP_N = 50                                   # 各市場の最新の組成年で、β の上位何社を一覧にするか

GICS_GROUP_NAMES = {
    1010: "エネルギー", 1510: "素材", 2010: "資本財", 2020: "商業・専門サービス", 2030: "運輸",
    2510: "自動車・自動車部品", 2520: "耐久消費財・アパレル", 2530: "消費者サービス", 2540: "メディア（旧分類）",
    2550: "一般消費財・サービス流通・小売", 3010: "生活必需品流通・小売", 3020: "食品・飲料・タバコ",
    3030: "家庭用品・パーソナル用品", 3510: "ヘルスケア機器・サービス", 3520: "医薬品・バイオ・ライフサイエンス",
    4010: "銀行", 4020: "金融サービス", 4030: "保険", 4040: "不動産（旧分類）", 4510: "ソフトウェア・サービス",
    4520: "テクノロジー・ハードウェア", 4530: "半導体・半導体製造装置", 5010: "電気通信サービス", 5020: "メディア・娯楽",
    5510: "公益事業", 6010: "不動産投資信託（REIT）", 6020: "不動産管理・開発"}

# ---- 企業名・GICS（組成月＝6月末時点の値）
_raw = {"TOPIX": get_jp_stock_char(bids=get_topix_bids(), start_date=START_DATE, end_date=END_DATE, batch_size=200),
        "米国": get_us_stock_char(bids=get_msci_world_us_bids(universe=US_UNIVERSE), start_date=START_DATE, end_date=END_DATE, batch_size=200)}
ATTR = {}
for m in MKTS:
    r = _raw[m]
    r = r[num(r["DATE"]) % 100 == FORM_MONTH]
    g = num(r["GICS"])
    ATTR[m] = pd.DataFrame({"Y": num(r["DATE"]).astype(int) // 100, "BID": r["BID"].astype(str).str.strip(),
                            "企業名": r["NAME"].astype(str).str.strip(), "GICS コード": g.astype("Int64"),
                            "業種グループ": (g // 10000).map(GICS_GROUP_NAMES).fillna((g // 10000).astype("Int64").astype(str))}
                           ).drop_duplicates(["Y", "BID"], keep="last")
del _raw

# ---- 日本の証券コード
CODE = None
if "bid_map" in globals():
    b = bid_map.assign(BID=bid_map["BID"].astype(str).str.strip())
    CODE = b[["BID", "SECURITY_CODE"]].drop_duplicates("BID", keep="last").rename(columns={"SECURITY_CODE": "証券コード"})

FIRST_COLS = ["組成年", "証券コード", "企業名", "業種", "業種グループ", "GICS コード", "サイズ", "グループ", "β", "景気に左右されやすい",
              "分類に使った ROE", "時価総額", "BID"]

sheets = {}
for m in MKTS:
    acc, _ = YP[m]
    # 市場全体の ROE（β の推定に使ったものと同じ定義）
    mem = FYR[m][["BID", "DATE"]].assign(Y=lambda t: t["DATE"] // 100)[["BID", "Y"]].drop_duplicates()
    a = acc.merge(mem, on=["BID", "Y"], how="inner")
    agg = a.groupby("Y")[["E", "B"]].sum()
    mroe = (agg["E"] / agg["B"]).rename("市場全体の ROE")
    # 企業 × 組成年：分類・β・企業名・業種・推定に使った過去の ROE
    f = VFY[(m, "通常")].assign(BID=lambda t: t["BID"].astype(str).str.strip())[
        ["Y", "BID", "size_g", "sector", "tier", "ROE_SORT", "CAP", "beta", "cyc"]].copy()
    f["業種"] = f["sector"].map(SECTOR_NAMES)
    f = f.merge(ATTR[m], on=["Y", "BID"], how="left")
    if m == "TOPIX" and CODE is not None:
        f = f.merge(CODE, on="BID", how="left")
    roe_w = a.assign(roe=a["E"] / a["B"]).pivot_table(index="BID", columns="Y", values="roe")
    for k in range(BETA_WIN):
        f[f"ROE（{k}年前）"] = [roe_w.at[b_, y - k] if (b_ in roe_w.index and (y - k) in roe_w.columns) else np.nan
                              for b_, y in zip(f["BID"], f["Y"])]
    f = f.rename(columns={"Y": "組成年", "size_g": "サイズ", "tier": "グループ", "ROE_SORT": "分類に使った ROE",
                          "CAP": "時価総額", "beta": "β", "cyc": "景気に左右されやすい"}).drop(columns="sector")
    f = f[[c for c in FIRST_COLS if c in f.columns] + [c for c in f.columns if c not in FIRST_COLS]]
    f = f.sort_values(["組成年", "サイズ", "β"], ascending=[True, True, False])

    mk_ = SHORT_MKT[m]
    sheets[f"{mk_}_全企業"] = f
    last = f["組成年"].max()
    sheets[f"{mk_}_最新上位"] = f[f["組成年"] == last].nlargest(TOP_N, "β")
    sheets[f"{mk_}_業種別"] = (f.groupby(["業種", "業種グループ"], dropna=False)
                               .agg(企業年数=("β", "size"), β_中央値=("β", "median"), β_平均=("β", "mean"),
                                    景気に左右されやすい割合=("景気に左右されやすい", "mean"))
                               .sort_values("β_中央値", ascending=False).reset_index())
    sheets[f"{mk_}_市場ROE"] = mroe.reset_index().rename(columns={"Y": "年"})
    # 景気に左右されやすい企業（同じ年・同じサイズの中で β の上位30%）を、組成年ごとに別シートに
    cyc = f[f["景気に左右されやすい"]]
    for y, g in cyc.groupby("組成年"):
        sheets[f"{mk_}_景気敏感_{y}"] = g.sort_values(["サイズ", "β"], ascending=[True, False])

with pd.ExcelWriter(OUT_XLSX) as w:
    for name, df in sheets.items():
        df.to_excel(w, sheet_name=name[:31], index=False)
print(f"{OUT_XLSX} に {len(sheets)} シートを出力：")
for k, v in sheets.items():
    print(f"  {k}（{len(v):,} 行）")
