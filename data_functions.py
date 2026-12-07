"""データ取得関数（先読み対策版）

ノートブックの「データ取得関数」のセルに、このファイルの中身をそのまま貼って使う。
`fetch_data(query, connection)` はお手元のものを import する。

前の版からの主な変更（先読み・取りこぼしの対策）
1. 時点ごとの構成銘柄の判定を追加
   - `get_msci_members()`：各月の MSCI の構成銘柄（DATE, BID）を返す
       universe="all"   … その月の MSCI の表にある銘柄（IMI 相当）
       universe="world" … MSCI World の構成銘柄（F_IDX = 10 かつ F_IDX_ND <> 0。元のコードの定義）
   - `get_us_stock_char(..., universe=...)` / `get_jp_stock_char(..., universe=...)`：
       各月の構成銘柄だけを SQL の段階で取得できる（None なら従来どおり絞らない）
   - `get_msci_component()` が F_IDX も返すようにした（元の定義で判定するため）
2. BID の一覧（`get_msci_world_us_bids()` / `get_topix_bids()`）は「取得対象の候補」。
   一度でも構成銘柄になった銘柄を含むので、**分析では必ず各月の構成銘柄の判定と組み合わせる**
   （候補の一覧だけで分析すると、後から指数に入った銘柄が過去にさかのぼって入る）
3. `get_rtn_data()`：国の判定を、その月に有効な ATR の行で行うようにした（将来の国の分類を使わない）。
   年ごとに分けて取得・キャッシュする（重いデータでも進むように）
4. 欠損コード：-999999998 だけでなく、-99999999 以下の値をすべて欠損にする
5. `get_topix_components()`：指数の所属期間の途中で証券コードが変わった銘柄が落ちないように、
   期間が「重なる」行を結合し、重なっている期間（FROM_DATE〜TO_DATE）を返すようにした
6. `check_update_timing()`：特徴量（ROE_ACT など）が何月に切り替わるかを集計する。
   その月に利用できる値か（決算発表の前に切り替わっていないか）の確認用
7. キャッシュのバージョンを v4 に上げた（SQL が変わったため、古いキャッシュは使わない）
"""
import hashlib
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd

# from xxxxx import fetch_data   # ← お手元の fetch_data を import する

# =====================================================================
# キャッシュ設定
# =====================================================================
# 実行時の作業フォルダ直下に cache/ を自動作成
CACHE_DIR = Path("cache")
CACHE_DIR.mkdir(parents=True, exist_ok=True)

# SQL・取得仕様を変更した際は変更する
# v2：ダミーBID「XXXXXXX」の除外に対応
# v4：先読み対策（時点ごとの構成銘柄、ATR の時点判定、欠損コード、TOPIX の期間の重なり）
_CACHE_VERSION = "v4"

# 除外するダミーBID（欠損として扱う）
_INVALID_BIDS = {"XXXXXXX"}

# この値以下は欠損コードとして扱う（-999999998 など）
_MISSING_THRESHOLD = -99999999

# MSCI の表の国コード
_MSCI_CTRY = {"USA": "US", "JPN": "JP", "US": "US", "JP": "JP"}

# MSCI World の構成銘柄の条件（元のコードの定義）
_MSCI_WORLD_FLAG = 10


def _cache_path(category, payload):
    """取得条件からキャッシュファイル名を生成する。"""
    key = json.dumps({"version": _CACHE_VERSION, "payload": payload}, ensure_ascii=False, sort_keys=True)
    digest = hashlib.sha256(key.encode("utf-8")).hexdigest()[:24]
    return CACHE_DIR / f"{category}_{digest}.pkl"


def _save_cache(df, path):
    """書き込み完了後に置き換え、中途半端な保存を避ける。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = path.with_suffix(".pkl.tmp")
    df.to_pickle(temporary_path)
    temporary_path.replace(path)


def _fetch_cached(query, connection, category, refresh=False):
    """キャッシュがあれば DB にアクセスせず読み込む。"""
    path = _cache_path(category, {"connection": connection, "query": query})
    if path.exists() and not refresh:
        return pd.read_pickle(path)
    df = _strip_str_cols(fetch_data(query, connection))
    _save_cache(df, path)
    return df


# =====================================================================
# 共通処理
# =====================================================================
def _strip_str_cols(df):
    """文字列の列だけ前後の空白を除去（全セルに関数を当てるより軽い）。"""
    for column in df.select_dtypes(include=["object", "string"]).columns:
        df[column] = df[column].str.strip()
    return df


def _format_seconds(seconds):
    """秒数を時:分:秒に変換する。"""
    seconds = max(0, int(seconds))
    hours, remainder = divmod(seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d}"


def _normalize_bids(bids):
    """BID の空欄・重複・ダミー値を除去する。"""
    series = pd.Series(list(bids), dtype="string").str.strip().dropna()
    series = series[series.ne("") & ~series.isin(_INVALID_BIDS)]
    # バッチ順を固定し、再実行時にキャッシュを再利用しやすくする
    return sorted(series.unique().tolist())


def _date_range(start_date, end_date):
    """年月の検証と、取得期間の確定。"""
    current_month = int(pd.Timestamp.today().strftime("%Y%m"))
    start_date = int(start_date)
    # None または 999999 なら現在年月まで
    if end_date is None or int(end_date) == 999999:
        end_date = current_month
    else:
        end_date = int(end_date)
    for name, value in (("start_date", start_date), ("end_date", end_date)):
        year, month = divmod(value, 100)
        if not (1 <= year <= 9999 and 1 <= month <= 12):
            raise ValueError(f"{name}はYYYYMM形式で指定してください。")
    end_date = min(end_date, current_month)
    if start_date > end_date:
        raise ValueError("start_dateはend_date以下にしてください。")
    return start_date, end_date


def _year_periods(start_date, end_date):
    """取得期間を1年ごとに分ける。"""
    return [(max(start_date, y * 100 + 1), min(end_date, y * 100 + 12)) for y in range(start_date // 100, end_date // 100 + 1)]


def _nz(alias, column):
    """欠損コード（-99999999 以下）を NULL にする SQL 式。"""
    return f"CASE WHEN {alias}.[{column}] <= {_MISSING_THRESHOLD} THEN NULL ELSE {alias}.[{column}] END"


def _universe_condition(universe, country, alias_bid="f.[BID]", alias_date="f.[DATE]"):
    """各月の MSCI の構成銘柄に限定する SQL 条件（universe=None なら空）。"""
    if universe is None:
        return ""
    if universe not in ("all", "world"):
        raise ValueError("universe は None / 'all' / 'world' を指定してください。")
    ctry = _MSCI_CTRY[country]
    flag = f"\n                AND m.[F_IDX] = {_MSCI_WORLD_FLAG}\n                AND m.[F_IDX_ND] <> 0" if universe == "world" else ""
    return f"""
        AND EXISTS (
            SELECT 1
            FROM [GLOBAL].[quants].[MSCI] AS m
            WHERE m.[BID] = {alias_bid}
                AND m.[DATE] = {alias_date}
                AND m.[CTRY] = '{ctry}'
                AND m.[BID] <> 'XXXXXXX'{flag}
        )"""


# =====================================================================
# TOPIX 構成銘柄の所属期間と証券コード
# =====================================================================
def get_topix_components(refresh=False):
    """TOPIX 構成銘柄の所属期間と証券コードを返す。

    指数の所属期間と証券コードの有効期間が「重なる」行を結合し、
    FROM_DATE・TO_DATE は重なっている期間を返す（所属期間の途中でコードが変わっても落ちない）。
    TO_DATE が NULL または 0 の場合は「継続中」として扱う。
    """
    query = """
    SELECT
        ind.[NRI_CODE],
        CASE WHEN ind.[FROM_DATE] >= cc.[FROM_DATE] THEN ind.[FROM_DATE] ELSE cc.[FROM_DATE] END
            AS FROM_DATE, -- 重なっている期間の開始日 int yyyymmdd
        CASE
            WHEN COALESCE(NULLIF(cc.[TO_DATE], 0), 99991231) < COALESCE(NULLIF(ind.[TO_DATE], 0), 99991231)
                THEN cc.[TO_DATE]
            ELSE ind.[TO_DATE]
        END AS TO_DATE,   -- 重なっている期間の終了日 int yyyymmdd（NULL / 0 は継続中）
        ind.[FROM_DATE] AS INDEX_FROM_DATE,
        ind.[TO_DATE] AS INDEX_TO_DATE,
        ind.[ITEM_DATA] AS INDEX_DATA,
        cc.[ITEM_DATA] AS SECURITY_CODE -- 証券コード
    FROM [IDSQE].[dbo].[STOCK_ISSUE_INDEX] AS ind
    INNER JOIN [IDSQE].[dbo].[COMPANY_CODE] AS cc
        ON ind.[NRI_CODE] = cc.[NRI_CODE]
        AND cc.[ITEM] = 'OLDCD'
        AND cc.[FROM_DATE] <= COALESCE(NULLIF(ind.[TO_DATE], 0), 99991231)
        AND COALESCE(NULLIF(cc.[TO_DATE], 0), 99991231) >= ind.[FROM_DATE]
    WHERE ind.[ITEM] = 'TOPIX'
    ORDER BY
        ind.[NRI_CODE],
        ind.[FROM_DATE],
        cc.[FROM_DATE];
    """
    return _fetch_cached(query, "idsqe", "topix_components", refresh=refresh)


def _get_bid_to_security_code_table(refresh=False):
    """主に TOPIX 構成銘柄用。SECURITY_CODE と BID の対応表（有効期間 FDATE〜TDATE つき）。"""
    query = """
    SELECT
        [FDATE],
        [TDATE],
        [BID],
        CASE
            WHEN LEFT([ID], 2) = 'JP'
                THEN RTRIM(SUBSTRING([ID], 3, LEN([ID])))
            ELSE RTRIM([ID])
        END AS SECURITY_CODE
    FROM [RISK_MODELS].[irddb_rskmdl_owner01].[JPN_ID]
    WHERE [IDTYPE] LIKE '%LOCALID%'
        AND [BID] IS NOT NULL
        AND [BID] <> 'XXXXXXX'; -- ダミーBIDを除外
    """
    return _fetch_cached(query, "riskmodels", "bid_security_code", refresh=refresh)


def get_topix_bids(refresh=False):
    """TOPIX 所属履歴がある銘柄の BID 一覧（取得対象の候補）を返す。

    注意：一度でも TOPIX に所属した銘柄をすべて含む。分析では、各月の所属判定
    （get_topix_components の FROM_DATE〜TO_DATE と、BID 対応表の FDATE〜TDATE）と必ず組み合わせる。
    """
    started = time.perf_counter()
    print("TOPIX構成銘柄を取得中（キャッシュ優先）...", flush=True)
    topix = get_topix_components(refresh=refresh)
    print("証券コードとBIDの対応表を取得中（キャッシュ優先）...", flush=True)
    bid_map = _get_bid_to_security_code_table(refresh=refresh)

    def normalize_code(series):
        return series.astype("string").str.strip().str.replace(r"\.0$", "", regex=True)

    topix_codes = normalize_code(topix["SECURITY_CODE"]).dropna().unique()
    mapping_codes = normalize_code(bid_map["SECURITY_CODE"])
    bids = _normalize_bids(bid_map.loc[mapping_codes.isin(topix_codes), "BID"])
    print(f"BID取得完了: {len(bids):,}銘柄 / {time.perf_counter() - started:.1f}秒", flush=True)
    return bids


# =====================================================================
# MSCI 構成銘柄
# =====================================================================
def get_msci_component(country="US", refresh=False):
    """country='US' or 'JP' の MSCI の表（各月の構成銘柄とフラグ）を返す。

    F_IDX（当日の指数フラグ）と F_IDX_ND（翌営業日の指数フラグ）の両方を返す。
    MSCI World の構成銘柄は F_IDX = 10 かつ F_IDX_ND <> 0（元のコードの定義）。
    """
    country = _MSCI_CTRY.get(country.strip().upper())
    if country is None:
        raise ValueError("countryは'US'または'JP'を指定してください。")
    query = f"""
    SELECT
        [DATE],     -- yyyymm
        [BID],
        [NAME],
        [F_IDX],    -- 当日の指数フラグ
        [F_IDX_ND], -- 翌営業日の指数フラグ
        [CTRY],     -- 国
        [GICS]      -- 業種
    FROM [GLOBAL].[quants].[MSCI]
    WHERE
        [CTRY] = '{country}'
        AND [BID] IS NOT NULL
        AND [BID] <> 'XXXXXXX'; -- ダミーBIDを除外
    """
    return _fetch_cached(query, "irddb", "msci_components", refresh=refresh)


def get_msci_members(country="US", universe="all", refresh=False):
    """各月の MSCI の構成銘柄（DATE, BID）を返す。先読みのないユニバースの判定に使う。

    universe="all"   : その月の MSCI の表にある銘柄（IMI 相当）
    universe="world" : MSCI World の構成銘柄（F_IDX = 10 かつ F_IDX_ND <> 0）
    """
    m = get_msci_component(country, refresh=refresh).copy()
    m["DATE"] = pd.to_numeric(m["DATE"], errors="coerce").astype("Int64")
    m["BID"] = m["BID"].astype("string").str.strip()
    if universe == "world":
        fi = pd.to_numeric(m["F_IDX"], errors="coerce")
        fnd = pd.to_numeric(m["F_IDX_ND"], errors="coerce")
        m = m[(fi == _MSCI_WORLD_FLAG) & (fnd != 0)]
    elif universe != "all":
        raise ValueError("universe は 'all' / 'world' を指定してください。")
    m = m[m["DATE"].notna() & m["BID"].notna() & ~m["BID"].isin(_INVALID_BIDS)]
    return m[["DATE", "BID"]].drop_duplicates().astype({"DATE": int}).reset_index(drop=True)


def get_msci_world_us_bids(start_date=None, end_date=None, universe="all", refresh=False):
    """MSCI の米国銘柄の BID 一覧（取得対象の候補）を返す。

    universe="all"   : MSCI の表に出てくる米国の銘柄（IMI 相当。前の版と同じ）
    universe="world" : MSCI World の構成銘柄になったことがある銘柄（F_IDX = 10 かつ F_IDX_ND <> 0）
    start_date=None  : 全収録期間から。指定ありなら、その期間に該当した銘柄から

    注意：期間中に一度でも該当した銘柄をすべて含む。分析では、各月の構成銘柄の判定
    （get_msci_members、または get_us_stock_char(..., universe=...)）と必ず組み合わせる。
    """
    started = time.perf_counter()
    date_condition = ""
    if start_date is not None:
        start_date, end_date = _date_range(start_date, end_date)
        date_condition = f"AND m.[DATE] BETWEEN {start_date} AND {end_date}"
    elif end_date is not None:
        raise ValueError("end_dateを指定する場合はstart_dateも指定してください。")
    if universe == "world":
        flag_condition = f"AND m.[F_IDX] = {_MSCI_WORLD_FLAG} AND m.[F_IDX_ND] <> 0"
    elif universe == "all":
        flag_condition = ""
    else:
        raise ValueError("universe は 'all' / 'world' を指定してください。")
    query = f"""
    SELECT DISTINCT
        m.[BID]
    FROM [GLOBAL].[quants].[MSCI] AS m
    WHERE m.[CTRY] = 'US'
        AND m.[BID] IS NOT NULL
        AND m.[BID] <> 'XXXXXXX'
        {flag_condition}
        {date_condition};
    """
    print(f"MSCI・米国銘柄のBIDを取得中（universe={universe}、キャッシュ優先）...", flush=True)
    frame = _fetch_cached(query, "irddb", "msci_world_us_bids", refresh=refresh)
    bids = _normalize_bids(frame["BID"])
    print(f"BID取得完了: {len(bids):,}銘柄 / {time.perf_counter() - started:.1f}秒", flush=True)
    return bids


# =====================================================================
# トータルリターン
# =====================================================================
def get_rtn_data(country="JPN", start_date=0, end_date=999999, universe=None, refresh=False):
    """指定国のリターン（配当込み・配当なし）を返す。country: JPN / USA、日付: YYYYMM。

    - 国の判定は、その月に有効な ATR の行（FDATE <= DATE <= TDATE）で行う（将来の国の分類を使わない）
    - universe：None（絞らない）/ 'all' / 'world'（各月の MSCI の構成銘柄に限定）
    - 1年ごとに分けて取得・キャッシュする（重いデータでも進むように。中断後は保存済みの年を再利用）

    注意：FORWARD（将来）のリターンは、t 月末から先のリターン。分析では「t 月末に分かる情報で組んだ
    ポートフォリオの、t 月末以降のリターン」として使う（ノートブックで時点の一致を確認する）。
    """
    country = country.strip().upper()
    if country not in ("JPN", "USA"):
        raise ValueError("countryはJPN / USAに対応しています。")
    start_date = max(int(start_date), 190001)
    start_date, end_date = _date_range(start_date, end_date)
    # 構成銘柄の条件は別名 mm で書く（外側の MKT の別名 m と区別する）
    universe_condition = ""
    if universe is not None:
        if universe not in ("all", "world"):
            raise ValueError("universe は None / 'all' / 'world' を指定してください。")
        ctry = _MSCI_CTRY[country]
        flag = f" AND mm.[F_IDX] = {_MSCI_WORLD_FLAG} AND mm.[F_IDX_ND] <> 0" if universe == "world" else ""
        universe_condition = f"""
        AND EXISTS (
            SELECT 1 FROM [GLOBAL].[quants].[MSCI] AS mm
            WHERE mm.[BID] = m.[BID] AND mm.[DATE] = m.[DATE] AND mm.[CTRY] = '{ctry}'{flag}
        )"""
    final_path = _cache_path(f"rtn_{country}_complete", {"country": country, "start_date": start_date, "end_date": end_date,
                                                         "universe": universe})
    if final_path.exists() and not refresh:
        print(f"リターンの完成データをキャッシュから読み込み中:\n  {final_path}", flush=True)
        return pd.read_pickle(final_path)

    periods = _year_periods(start_date, end_date)
    frames = []
    all_started = time.perf_counter()
    for i, (ps, pe) in enumerate(periods, start=1):
        query = f"""
        SELECT
            m.[DATE],
            m.[BID],
            -- 配当込みリターン
            {_nz('m', 'DRTNP')} AS TOTAL_RETURN_PAST_1M,
            {_nz('m', 'DRTNF')} AS TOTAL_RETURN_FORWARD_1M,
            {_nz('m', 'DRTNP12')} AS TOTAL_RETURN_PAST_12M,
            {_nz('m', 'DRTNF12')} AS TOTAL_RETURN_FORWARD_12M,
            -- 配当なしリターン
            {_nz('m', 'RTNP')} AS PRICE_RETURN_PAST_1M,
            {_nz('m', 'RTNF')} AS PRICE_RETURN_FORWARD_1M,
            {_nz('m', 'RTNP12')} AS PRICE_RETURN_PAST_12M,
            {_nz('m', 'RTNF12')} AS PRICE_RETURN_FORWARD_12M,
            -- 0〜12：DRTNP12 / DRTNF12 の計算で用いられた月数
            m.[AVAILMP] AS PAST_VALID_MONTHS,
            m.[AVAILMF] AS FORWARD_VALID_MONTHS
        FROM [GLOBAL].[dbo].[MKT] AS m
        WHERE m.[DATE] BETWEEN {ps} AND {pe}
            AND m.[BID] IS NOT NULL
            AND m.[BID] <> 'XXXXXXX'
            AND EXISTS (
                SELECT 1
                FROM [GLOBAL].[quants].[ATR] AS a
                WHERE a.[GID] = m.[GID]
                    AND a.[CTRY_P] = '{country}'
                    AND a.[FDATE] <= m.[DATE]
                    AND (a.[TDATE] >= m.[DATE] OR a.[TDATE] IS NULL)
            ){universe_condition};
        """
        cached = _cache_path("rtn_batch", {"connection": "irddb", "query": query}).exists() and not refresh
        print(f"[{i}/{len(periods)}] リターン {ps}〜{pe} / {'キャッシュ' if cached else 'DB'}読み込み中...", flush=True)
        try:
            frame = _fetch_cached(query, "irddb", "rtn_batch", refresh=refresh)
        except Exception:
            print(f"取得失敗: {ps}〜{pe}。refresh=False で再実行すると、保存済みの年を再利用します。", flush=True)
            raise
        frames.append(frame)
        elapsed = time.perf_counter() - all_started
        print(f"  完了: {len(frame):,}行 / 経過{_format_seconds(elapsed)} / 残り目安{_format_seconds(elapsed / i * (len(periods) - i))}", flush=True)
    result = pd.concat(frames, ignore_index=True)
    del frames
    n0 = len(result)
    result = result.drop_duplicates(["DATE", "BID"])
    if len(result) < n0:
        print(f"同じ年月×BID の重複を {n0 - len(result):,} 行除いた（最初の行を残す）", flush=True)
    _save_cache(result, final_path)
    print(f"リターン取得完了: {len(result):,}行 / {result['BID'].nunique():,}銘柄 / 保存先: {final_path}", flush=True)
    return result


# =====================================================================
# 取得する特徴量
# =====================================================================
_CHARACTERISTIC_COLUMNS = (
    # 必須
    "ROE_ACT",  # [実績]自己資本利益率
    "BP_ACT",   # [実績]B/P
    "EQ_GRW",   # [実績]自己資本成長率
    "EP_ACT",   # [実績]E/P
    "NPY",      # 純株主還元利回り
    "GPY",      # 総株主還元利回り
    "TMV",      # 時価総額（企業ベース）

    # 仮取得
    "NIS_ACT",  # [実績]売上高純利益率
    "TA_TO",    # [実績]総資産回転率
    "EQR",      # 自己資本比率
    "TA_GRW",   # [実績]総資産成長率
    "ROA_ACT",  # [実績]総資産利益率
    "GPA_ACT",  # [実績]売上総利益／総資産
    "OIS_ACT",  # [実績]売上高営業利益率
    "OCF_TA",   # 営業CF／総資産
    "TD_TA",    # [実績]有利子負債／総資産
    "MV",       # 時価総額（証券ベース）

    # 今後の分析用
    # "ROE_EST",  # [予想]自己資本利益率
    # "EP_EST",   # [予想]E/P
    # "BP_EST",   # [予想]B/P
    # "NIS_EST",  # [予想]売上高純利益率
)


# =====================================================================
# 年 × 銘柄バッチに分割して特徴量を取得（共通処理）
# =====================================================================
def _get_stock_char(bids, country, start_date=200001, end_date=None, batch_size=200, universe=None, members_only=False,
                    refresh=False):
    """指定 BID の特徴量を、年・銘柄で分割して取得する。

    Args:
        bids: 取得対象の BID 一覧（候補）。
        country: JPN / USA。
        start_date: 開始年月（YYYYMM）。
        end_date: 終了年月。None または 999999 なら現在年月まで。
        batch_size: 1回の SQL で取得する銘柄数。
        universe: None（絞らない）/ 'all'（各月の MSCI の表にある銘柄）/ 'world'（各月の MSCI World 構成銘柄）。
            先読みのない分析をするには、ここで絞るか、ノートブック側で各月の構成銘柄と突き合わせる。
        members_only: 互換のため残している。True は universe='all' と同じ（前の版の動き）。
        refresh: True ならキャッシュを使わず DB から取得。

    Note:
        - GICS・NAME・国は、その月に有効な ATR の行（FDATE <= DATE <= TDATE）から取る（時点ごとの分類）。
        - 特徴量の値は FACTOR の DATE の値をそのまま返す（日付はずらさない）。その月に利用できる値かどうかは
          check_update_timing() で確認できる。
        - 完成データと各バッチをキャッシュする。中断後も同じ条件で再実行すれば保存済みバッチを再利用する。
    """
    if country not in ("JPN", "USA"):
        raise ValueError("countryはJPN / USAに対応しています。")
    if members_only and universe is None:
        universe = "all"
    start_date, end_date = _date_range(start_date, end_date)
    batch_size = int(batch_size)
    if batch_size <= 0:
        raise ValueError("batch_sizeは正の整数にしてください。")

    bids = _normalize_bids(bids)
    output_columns = ["DATE", "BID", "GICS", "NAME", *_CHARACTERISTIC_COLUMNS]
    if not bids:
        print("対象BIDがありません。", flush=True)
        return pd.DataFrame(columns=output_columns)

    # 完成データのキャッシュ（バッチサイズを変えても、取得条件が同じなら再利用する）
    final_path = _cache_path(f"stock_char_{country}_complete",
                             {"bids": bids, "country": country, "start_date": start_date, "end_date": end_date,
                              "universe": universe, "columns": list(_CHARACTERISTIC_COLUMNS)})
    if final_path.exists() and not refresh:
        print(f"完成データをキャッシュから読み込み中:\n  {final_path}", flush=True)
        result = pd.read_pickle(final_path)
        print(f"読み込み完了: {len(result):,}行 / {result['BID'].nunique():,}銘柄 （DBアクセスなし）", flush=True)
        return result

    periods = _year_periods(start_date, end_date)
    batches_per_year = (len(bids) + batch_size - 1) // batch_size
    total_tasks = len(periods) * batches_per_year
    factor_columns = ",\n                ".join(f"{_nz('f', c)} AS [{c}]" for c in _CHARACTERISTIC_COLUMNS)
    membership_condition = _universe_condition(universe, country)

    print(f"\n取得開始\n  国: {country}\n  対象銘柄（候補）: {len(bids):,}\n  対象期間: {start_date}〜{end_date}\n"
          f"  各月の構成銘柄に限定: {universe}\n  分割単位: 1年 × 最大{batch_size}銘柄\n  総処理数: {total_tasks:,}\n"
          f"  キャッシュ: {'更新' if refresh else '優先利用'}\n", flush=True)

    frames = []
    completed = 0
    total_rows = 0
    all_started = time.perf_counter()
    for period_start, period_end in periods:
        for batch_number, offset in enumerate(range(0, len(bids), batch_size), start=1):
            batch = bids[offset:offset + batch_size]
            bid_sql = ", ".join("'" + bid.replace("'", "''") + "'" for bid in batch)
            query = f"""
            SELECT
                -- ====== 識別情報・業種（その月に有効な ATR の行） ======
                f.[DATE], -- 年月（YYYYMM）
                f.[BID],  -- Barra ID
                a.[GICS], -- 対象年月の GICS 業種コード
                a.[NAME], -- 銘柄名
                {factor_columns}
            FROM [GLOBAL].[quants].[FACTOR] AS f
            INNER JOIN [GLOBAL].[quants].[ATR] AS a
                ON a.[GID] = f.[GID]
                AND a.[CTRY_P] = '{country}'
                AND a.[FDATE] <= f.[DATE]
                AND (a.[TDATE] >= f.[DATE] OR a.[TDATE] IS NULL)
            WHERE f.[BID] IN ({bid_sql})
                AND f.[BID] <> 'XXXXXXX' -- ダミーBIDを除外
                AND f.[DATE] BETWEEN {period_start} AND {period_end}
                {membership_condition};
            """
            batch_path = _cache_path("stock_char_batch", {"connection": "irddb", "query": query})
            source = "キャッシュ" if (batch_path.exists() and not refresh) else "DB"
            print(f"[{completed + 1}/{total_tasks}] {period_start}〜{period_end} / 銘柄バッチ {batch_number}/{batches_per_year} "
                  f"({len(batch)}銘柄) / {source}読み込み中...", flush=True)
            batch_started = time.perf_counter()
            try:
                frame = _fetch_cached(query, "irddb", "stock_char_batch", refresh=refresh)
            except Exception:
                print(f"取得失敗: {period_start}〜{period_end} / 銘柄バッチ{batch_number}\n"
                      "refresh=Falseで再実行すると、保存済みバッチを再利用します。", flush=True)
                raise
            frames.append(frame)
            completed += 1
            total_rows += len(frame)
            elapsed = time.perf_counter() - all_started
            remaining = elapsed / completed * (total_tasks - completed)
            print(f"  完了: {len(frame):,}行 / {time.perf_counter() - batch_started:.1f}秒\n"
                  f"  全体: {completed / total_tasks:.1%} / 累計{total_rows:,}行 / 経過{_format_seconds(elapsed)} / "
                  f"残り目安{_format_seconds(remaining)}", flush=True)

    print("\n全バッチ完了。データを結合・保存中...", flush=True)
    result = pd.concat(frames, ignore_index=True)
    del frames
    n0 = len(result)
    result = result.drop_duplicates(["DATE", "BID"])            # ATR の有効期間の重なりによる重複を除く
    if len(result) < n0:
        print(f"同じ年月×BID の重複を {n0 - len(result):,} 行除いた（最初の行を残す）", flush=True)
    _save_cache(result, final_path)
    print(f"全処理完了: {len(result):,}行 / {result['BID'].nunique():,}銘柄 / 所要時間 "
          f"{_format_seconds(time.perf_counter() - all_started)}\n保存先: {final_path}", flush=True)
    return result


# =====================================================================
# 日本株用
# =====================================================================
def get_jp_stock_char(bids, start_date=200001, end_date=None, batch_size=200, universe=None, refresh=False):
    """指定 BID の日本株特徴量を取得する。

    universe：None（絞らない）/ 'all' / 'world'（各月の MSCI 日本の構成銘柄に限定）。
    TOPIX の所属判定は、ノートブック側で get_topix_components と BID 対応表の有効期間を使って行う。
    """
    return _get_stock_char(bids=bids, country="JPN", start_date=start_date, end_date=end_date, batch_size=batch_size,
                           universe=universe, refresh=refresh)


# 前の回答の関数名でも呼び出せるようにする
def get_jp_stock_char_by_year(bids, start_date=200001, end_date=None, batch_size=200, refresh=False):
    return get_jp_stock_char(bids=bids, start_date=start_date, end_date=end_date, batch_size=batch_size, refresh=refresh)


# =====================================================================
# 米国株用
# =====================================================================
def get_us_stock_char(bids, start_date=200001, end_date=None, batch_size=200, universe=None, members_only=False,
                      refresh=False):
    """指定 BID の米国株特徴量を取得する。

    universe：None（絞らない）/ 'all'（各月の MSCI の表にある銘柄、IMI 相当）/ 'world'（各月の MSCI World 構成銘柄）。
    members_only=True は universe='all' と同じ（前の版との互換）。
    """
    return _get_stock_char(bids=bids, country="USA", start_date=start_date, end_date=end_date, batch_size=batch_size,
                           universe=universe, members_only=members_only, refresh=refresh)


# =====================================================================
# 取得結果の確認
# =====================================================================
def check_stock_data(df, label):
    """年月×BID の重複や取得期間を確認する。"""
    print(f"\n====== {label} ======")
    print(f"総行数: {len(df):,}")
    if df.empty:
        print("データがありません。")
        return
    counts = df.groupby(["DATE", "BID"]).size()
    print(f"銘柄数: {df['BID'].nunique():,}")
    print(f"年月数: {df['DATE'].nunique():,}")
    print(f"期間: {df['DATE'].min()} 〜 {df['DATE'].max()}")
    print(f"年月×BIDの組数: {len(counts):,}")
    print(f"同じ年月×BIDの最大行数: {counts.max()}")
    print(f"重複による追加行数: {len(df) - len(counts):,}")
    print("ダミーBIDの行数:", f"{df['BID'].isin(_INVALID_BIDS).sum():,}")
    if counts.gt(1).any():
        print("\n行数が多い年月×BID:")
        print(counts.nlargest(10))


def check_update_timing(df, column="ROE_ACT", label=""):
    """特徴量が何月に切り替わるか（前月から値が変わった月）を集計する。

    その月に利用できる値なら、12月決算の多い米国では、決算発表のある2〜4月に切り替わりが集中するはず。
    1月（決算期末の直後）に集中している場合は、発表前の値が入っている（先読み）おそれがある。
    戻り値：月（1〜12）ごとの切り替わりの件数と割合。
    """
    d = df[["DATE", "BID", column]].dropna().copy()
    d["DATE"] = pd.to_numeric(d["DATE"], errors="coerce").astype(int)
    d = d.sort_values(["BID", "DATE"])
    prev = d.groupby("BID")[column].shift(1)
    prev_date = d.groupby("BID")["DATE"].shift(1)
    mi = (d["DATE"] // 100) * 12 + d["DATE"] % 100
    pmi = (prev_date // 100) * 12 + prev_date % 100
    consecutive = (mi - pmi) == 1
    changed = consecutive & prev.notna() & ~np.isclose(d[column], prev)
    m = (d.loc[changed, "DATE"] % 100).value_counts().reindex(range(1, 13), fill_value=0)
    out = pd.DataFrame({"切り替わりの件数": m, "割合": m / max(m.sum(), 1)})
    out.index.name = "月"
    print(f"\n====== {column} が切り替わる月 {label} ======")
    print(f"切り替わりの件数: {int(m.sum()):,}（連続する月の組 {int(consecutive.sum()):,} のうち {m.sum() / max(consecutive.sum(), 1):.1%}）")
    print(out.to_string(formatters={"割合": "{:.1%}".format}))
    return out
