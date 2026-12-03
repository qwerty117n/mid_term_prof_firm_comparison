"""
[GLOBAL].[quants].[FACTOR] から銘柄特性を取得する関数（軽量化した修正版）

元の get_stock_characteristics からの変更点
1. 最後の列（元は MV）の後ろのカンマを削除（予想の列がコメントアウトされているため、FROM の直前にカンマが残り文法エラーになっていた）
2. ATR との期間の結合で `OR a.[TDATE] IS NULL` をやめ、ISNULL(...) を使う（OR があるとインデックスが使われにくく、遅くなる）
3. ATR の日付の形式（yyyymm / yyyymmdd）に合わせて比較できるようにした（ATR_DATE_IS_YYYYMMDD で切り替え）
4. 必要な月だけを取る（既定は 3月と6月。毎年6月末に組成し、財務を3か月遅らせる分析に必要な月）
5. 無効な BID（'XXXXXXX'）を除く
6. 列はまず必須のものだけ。デュポン分解などの列は extra_cols=True で追加する

使い方の例
    df = get_stock_characteristics("JPN", 202001, 202012)            # まず短い期間で、終わるか確認する
    df = get_stock_characteristics("USA", 200001, 202612, extra_cols=True)

前提：fetch_data（社内DB接続関数）が定義されていること
"""

# ATR の FDATE / TDATE が yyyymmdd 形式なら True、yyyymm 形式なら False（DB で確認して設定する）
ATR_DATE_IS_YYYYMMDD = True


def _strip_str_cols(df):
    """文字列の列だけ前後の空白を除去（全セルに関数を当てるより軽い）"""
    for c in df.select_dtypes(include="object").columns:
        df[c] = df[c].str.strip()
    return df


def get_stock_characteristics(country="JPN", start_date=200001, end_date=999999,
                              months=(3, 6), extra_cols=False):
    """指定国の銘柄特性と対象年月の GICS・銘柄名を取得する（指定した月だけ）。日付は YYYYMM 形式。

    country    : 'JPN' / 'USA'（ATR の CTRY_P）
    start_date : 開始年月（YYYYMM）
    end_date   : 終了年月（YYYYMM）
    months     : 取得する月（例：(3, 6)。None なら全月）
    extra_cols : True ならデュポン分解・利益の質などの列も取得する
    """
    start_date = int(start_date)
    end_date = int(end_date)

    extra = """,
        NULLIF(f.[NIS_ACT], -999999998) AS NIS_ACT, -- [実績]売上高純利益率
        NULLIF(f.[TA_TO],   -999999998) AS TA_TO,   -- [実績]総資産回転率
        NULLIF(f.[EQR],     -999999998) AS EQR,     -- 自己資本比率
        NULLIF(f.[TA_GRW],  -999999998) AS TA_GRW,  -- [実績]総資産成長率
        NULLIF(f.[ROA_ACT], -999999998) AS ROA_ACT, -- [実績]総資産利益率
        NULLIF(f.[GPA_ACT], -999999998) AS GPA_ACT, -- [実績]売上総利益/総資産
        NULLIF(f.[OIS_ACT], -999999998) AS OIS_ACT, -- [実績]売上高営業利益率
        NULLIF(f.[OCF_TA],  -999999998) AS OCF_TA,  -- 営業CF/総資産
        NULLIF(f.[TD_TA],   -999999998) AS TD_TA,   -- [実績]有利子負債/総資産
        NULLIF(f.[MV],      -999999998) AS MV       -- 時価総額（証券ベース）""" if extra_cols else ""

    # ATR の期間との比較（OR を使わない）
    if ATR_DATE_IS_YYYYMMDD:
        period_cond = """
        AND a.[FDATE] / 100 <= f.[DATE]
        AND ISNULL(a.[TDATE], 99999999) / 100 >= f.[DATE]"""
    else:
        period_cond = """
        AND a.[FDATE] <= f.[DATE]
        AND ISNULL(a.[TDATE], 999999) >= f.[DATE]"""

    month_cond = ""
    if months:
        month_cond = f"\n      AND f.[DATE] % 100 IN ({', '.join(str(int(m)) for m in months)})"

    QUERY = f"""
    SELECT
        -- ====== 識別情報・業種 ======
        f.[DATE], -- 年月(YYYYMM)
        f.[BID],  -- Barra ID
        a.[GICS], -- 対象年月のGICS業種コード
        a.[NAME], -- 銘柄名

        -- ====== 必須 ======
        NULLIF(f.[ROE_ACT], -999999998) AS ROE_ACT, -- [実績]自己資本利益率
        NULLIF(f.[BP_ACT],  -999999998) AS BP_ACT,  -- [実績]B/P
        NULLIF(f.[EQ_GRW],  -999999998) AS EQ_GRW,  -- [実績]自己資本成長率（%）
        NULLIF(f.[EP_ACT],  -999999998) AS EP_ACT,  -- [実績]E/P
        NULLIF(f.[NPY],     -999999998) AS NPY,     -- 純株主還元利回り
        NULLIF(f.[GPY],     -999999998) AS GPY,     -- 総株主還元利回り
        NULLIF(f.[TMV],     -999999998) AS TMV      -- 時価総額（企業ベース）。最後の列の後ろにカンマを付けない{extra}

        -- ====== 今後の分析用（使うときは各行の先頭のカンマごとコメントを外す） ======
        -- ,NULLIF(f.[ROE_EST], -999999998) AS ROE_EST -- [予想]自己資本利益率
        -- ,NULLIF(f.[EP_EST],  -999999998) AS EP_EST  -- [予想]E/P
        -- ,NULLIF(f.[BP_EST],  -999999998) AS BP_EST  -- [予想]B/P
        -- ,NULLIF(f.[NIS_EST], -999999998) AS NIS_EST -- [予想]売上高純利益率
    FROM [GLOBAL].[quants].[FACTOR] AS f
    INNER JOIN [GLOBAL].[quants].[ATR] AS a
        ON  a.[GID] = f.[GID]
        AND a.[CTRY_P] = '{country}'{period_cond}
    WHERE f.[DATE] BETWEEN {start_date} AND {end_date}{month_cond}
      AND f.[BID] <> 'XXXXXXX';
    """
    return _strip_str_cols(fetch_data(QUERY, "irddb"))


def get_stock_characteristics_by_year(country="JPN", start_date=200001, end_date=999999,
                                      months=(3, 6), extra_cols=False):
    """上の関数を1年ずつ呼び出してつなげる（1回のクエリが重くて終わらない場合に使う）"""
    import pandas as pd

    out = []
    for y in range(int(start_date) // 100, int(end_date) // 100 + 1):
        lo, hi = max(int(start_date), y * 100 + 1), min(int(end_date), y * 100 + 12)
        if lo > hi:
            continue
        df = get_stock_characteristics(country, lo, hi, months=months, extra_cols=extra_cols)
        print(f"  特徴量 {country} {y}年：{len(df):,} 行")
        out.append(df)
    return pd.concat(out, ignore_index=True) if out else pd.DataFrame()
