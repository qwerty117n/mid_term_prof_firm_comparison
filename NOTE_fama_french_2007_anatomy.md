# 論文ノート：Fama & French (2007) "The Anatomy of Value and Growth Stock Returns"

> Fama, E. F., & French, K. R. (2007). "The Anatomy of Value and Growth Stock Returns." *Financial Analysts Journal*, 63(6), 44–54.
> このノートは SSRN 版（id 806664、"This draft: August 2007"）をもとにしている。ページ番号は SSRN 版の本文下部の番号。
> 引用は理解に必要な最小限の短い抜粋にとどめた。全文は原典を参照すること。

---

## 0. 一言でいうと

株式の年間リターンを **「配当」＋「簿価（株主資本）の成長」＋「P/B の変化」** に分解し、
バリュー株と成長株のリターンの差がどこから来るかを調べた論文。

結論：**差の大部分は「P/B の収束（convergence）」から来る**。
成長株（高 P/B）は、高収益・高成長が続かないので P/B が下がる。バリュー株（低 P/B）は、一部の企業の収益性が改善するので P/B が上がる。

> "We break average returns on value and growth portfolios into dividends and three sources of capital gain, (i) growth in book equity primarily due to earnings retention, (ii) convergence in price-to-book ratios (P/B) due to mean reversion in profitability and expected returns, and (iii) upward drift in P/B during 1927-2006."
> （Abstract）

**この研究との関係**：論文の主役は「バリュー vs 成長」だが、その仕組みとして**収益性の平均回帰**が中心にある。
「高収益企業を買ったときに、稼いだ分がリターンとして残るのか、それとも P/B の縮小で消えるのか」を測る道具として、そのまま収益性ファクターに使える（→ 第6章）。

---

## 1. 問題設定

バリュー株（低 P/B）は成長株（高 P/B）より平均リターンが高い（バリュー・プレミアム）。その**源泉**を理解したい。

> "Value stocks (with low ratios of price to book value) have higher average returns than growth stocks (high price-to-book ratios). … Our goal is a better understanding of the sources of this value premium in returns."
> （p.1）

---

## 2. 分解の式

### 2-1. 出発点：配当と値上がり
1年間のリターンは、配当利回りと値上がり（キャピタルゲイン）に分かれる。

> (1)  1 + R<sub>t+1</sub> = D<sub>t+1</sub>/P<sub>t</sub> + P<sub>t+1</sub>/P<sub>t</sub>
> （p.1）

### 2-2. 値上がりを「簿価の成長」と「P/B の変化」に分ける
株価 ＝ P/B × 簿価 なので、値上がり率は「簿価の成長率 × P/B の変化率」に分けられる。

> (2)  1 + R<sub>t+1</sub> = D<sub>t+1</sub>/P<sub>t</sub> + [B<sub>t+1</sub>/B<sub>t</sub>] × [(P<sub>t+1</sub>/B<sub>t+1</sub>) / (P<sub>t</sub>/B<sub>t</sub>)]
> （p.1）

簿価の成長は、主に**利益を内部に残すこと（内部留保）**から生まれる。Miller–Modigliani の配当無関連命題によれば、配当として払わずに残した1ドルは、株主にとって1ドルの価値の増加になるはず。

> "Capital gains from earnings retention follow from the dividend irrelevance theorem of Miller and Modigliani (1961). Specifically, an additional dollar of time t+1 earnings retained rather than distributed as dividends should result in an additional dollar of capital value for old shareholders at t+1."
> （p.1）

### 2-3. 連続複利（対数）にして足し算にする
掛け算のままだと平均を取れないので、対数にして足し算の形にする。

> (5)  ln(P<sub>t,t+1</sub>/P<sub>t</sub>) = ln(PB<sub>t,t+1</sub>/PB<sub>t</sub>) + ln(B<sub>t,t+1</sub>/B<sub>t</sub>)
> （p.7）

**ポイント**：これは**恒等式**（定義から必ず成り立つ式）。何かを仮定して推定しているわけではない。

---

## 3. 重要な概念

### 3-1. 「入れ替えなし」の P/B（un-refreshed）
PB<sub>t,t+1</sub> は、**t 時点で組み入れた銘柄のまま**、t+1 時点で測った P/B。t+1 時点で組み直したポートフォリオの P/B ではない。

> "PB<sub>t,t+1</sub> = P<sub>t,t+1</sub>/B<sub>t,t+1</sub>, the price-to-book ratio at t+1 of the stocks allocated to the portfolio at t."
> （p.5）

### 3-2. P/B の変化を「ドリフト」と「収束」に分ける

| 成分 | 定義 | 意味 |
|---|---|---|
| ドリフト | 組み直したポートフォリオの P/B の変化（t → t+1） | 市場全体・そのタイプ全体の P/B の上がり下がり（長期的な期待収益性や割引率の変化） |
| 収束 | 入れ替えなしの P/B の変化 − ドリフト | 銘柄が**別のタイプへ移る**ことによる P/B の変化 |

> "we define convergence as the average difference between the CC growth rates of a portfolio's un-refreshed and refreshed P/B"
> （p.12）

> "convergence measures the increase in P/B that occurs as some value firms prosper and migrate towards growth, or the decline in P/B that occurs as some growth firms falter and move toward value."
> （p.12）

### 3-3. P/B が変わらなければ、リターン ＝ 配当利回り ＋ 簿価の成長
この論文の考え方の土台。P/B が一定と期待されるなら、期待リターンは配当利回りと簿価の成長率だけで決まる。
P/B が動くと期待される（収束がある）からこそ、P/B の変化が重要になる。

> "suppose the price-to-book ratio for the stocks allocated to a portfolio at t is not expected to change from t to t+1. Then (3) and (4) imply that the portfolio's expected (gross) return is just the expected dividend yield … plus the expected (gross) rate of growth of book equity"
> （p.6）

---

## 4. なぜ P/B は「収束」するのか（経済的なストーリー）

1. 組成時、成長株は**高収益・高成長**、バリュー株は**低収益・低成長**。
   > "Growth firms tend to be highly profitable and fast-growing, while value firms are less profitable and grow less rapidly if at all"（p.2）
2. 競争や成長機会の消化によって、成長株の高い収益性は失われていく。
   > "Competition from other firms, however, tends to erode the high profitability of growth firms, and profitability also declines as they exercise their most profitable growth options."（p.2）
3. 逆にバリュー企業は、リストラなどで収益性が改善し、P/B が上がる。
   > "price-to-book ratios of value portfolios tend to rise in the years after portfolio formation as some value firms restructure, their profitability improves, and they are rewarded by the market with lower costs of equity capital and higher stocks prices."（p.2）
4. この「P/B が極端でなくなる」傾向を**収束**と呼ぶ。
   > "The tendency of price-to-book ratios to become less extreme after stocks are placed in value and growth portfolios is what we call convergence."（p.2）

**つまり、収束の正体は「収益性（と期待リターン）の平均回帰」**。高収益企業が高収益でなくなれば、高い P/B は維持できない。

---

## 5. 主な結果（米国 1927〜2006、論文 Table 1）

年平均（連続複利、%）。S/B ＝ 小型/大型、G/N/V ＝ 成長/中立/バリュー。

| | 総リターン | 配当 | 簿価の成長 | P/B の変化（入れ替えなし） | ドリフト | 収束 |
|---|---|---|---|---|---|---|
| 市場 | 9.83 | 3.91 | 5.20 | 0.72 | 1.02 | −0.30 |
| 小型・成長（SG） | 8.69 | 2.98 | **13.32** | −7.61 | 1.25 | **−8.86** |
| 小型・バリュー（SV） | 14.44 | 3.21 | **−4.03** | 15.26 | 1.81 | **+13.45** |
| 大型・成長（BG） | 9.18 | 3.39 | **10.30** | −4.50 | 0.88 | **−5.38** |
| 大型・バリュー（BV） | 11.82 | 4.69 | **0.82** | 6.31 | 1.24 | **+5.07** |

読み方：
- **成長株**：簿価は大きく伸びる（たくさん投資・内部留保する）が、P/B が下がって（収束がマイナス）相殺される。
  > "Firms invest a lot in the year after they are allocated to growth portfolios."（p.10）
- **バリュー株**：簿価はほとんど伸びない（小型ではむしろ縮む）が、P/B が大きく上がる（収束がプラス）。
- **ドリフト**は小さく、各ポートフォリオで似た大きさ。差を生んでいるのは**収束**。
  > "Relative to convergence, drift is a minor factor in average returns."（Abstract）

---

## 6. なぜこの分解が「収益性ファクターが効く／効かない」に重要なのか

ここが本研究にとっての要点（論文自体は収益性ファクターを扱っていないので、以下は論文の枠組みを当てはめた整理）。

### 6-1. 高収益企業は「稼いだ分」では必ず勝つ
クリーンサープラス（簿価 ＝ 前期の簿価 ＋ 利益 − 株主への還元）から、

> 簿価の成長 ＋ 還元 ≈ 利益（＝ ROE × 簿価）

なので、**ROE が高い企業ほど「簿価の成長 ＋ 還元」は機械的に大きい**。
論文の 3-3 の考え方どおり、もし P/B が変わらなければ、高収益企業のリターンは必ず低収益企業より高くなる。

### 6-2. しかし高収益企業は高い P/B で買われ、その P/B は縮む
論文の第4章のストーリーどおり、高収益企業は高い P/B を付けられているが、収益性が平均回帰すると P/B は下がる（収束がマイナス）。

### 6-3. したがって、収益性プレミアムの有無は「綱引き」で決まる

> **高収益 − 低収益 のリターン差 ＝ 稼いだ分の差（簿価の成長 ＋ 還元）＋ P/B の変化の差（ドリフト ＋ 収束）**

- 稼いだ分の差 ＞ 収束による P/B の縮小 → **収益性プレミアムが出る（効く）**
- 稼いだ分の差 ≈ 収束による P/B の縮小 → **プレミアムは出ない（効かない）**

この分解を使うと、「効かない」ときに**どちら側が原因か**を区別できる。
- 稼ぎが足りないのか（高収益企業がそれほど稼がない・還元しない）
- P/B の縮みが大きすぎるのか（高収益が長続きしない、または最初の P/B が高すぎる）

### 6-4. 合理的か行動的かは、この分解だけでは決まらない
論文も強調しているとおり、収束が**予想されて値段に織り込まれている**（合理的な見方）のか、**投資家が予想できずに驚いている**（行動的な見方）のかは区別できない。ただし、分解そのものはどちらの立場でも成り立つ。

> "the dividend yield and the components of the capital gain return in (2) capture the core sources of average return, irrespective of one's view about whether pricing is rational or irrational."
> （p.3）

> "Rationalists like Fama and French (1995) would argue that convergence in the profitability, growth, and expected returns of value and growth stocks is anticipated and so built into the forward-looking prices of stocks."
> （p.15）

> "Investors are thus surprised by the deterioration in profitability and growth that tends to occur after stocks move to the growth category and the improvement after stocks are allocated to value portfolios."
> （p.15、行動的な見方の説明）

### 6-5. これまでの結果への当てはめ（2026年12月時点）

高収益 − 低収益（大型・小型の平均、年平均 %）

| | 米国（MSCI） | TOPIX |
|---|---|---|
| 総リターン | +1.92 | −0.86 |
| 稼いだ分（簿価の成長 ＋ 純還元） | +13.4 | +8.5 |
| 　うち純還元利回り | +3.00 | +0.44 |
| 収束 | −11.8 | −11.0 |
| P/B の変化が打ち消した割合 | 86% | 110% |

- 収束（P/B の縮み方）は日米でほぼ同じ。
- 違いは**稼いだ分**、特に**株主への還元**。日本の高収益企業は、P/B の縮小を上回るほどは稼いで還元していない。
- 論文の言葉で言えば、日本でも米国でも高収益企業は「成長株」と同じように P/B が収束する。ただ、米国ではそれを上回る稼ぎがある。

---

## 7. 推定上の注意（論文の手続き）

- **組成**：毎年6月末、サイズ（NYSE 中央値）× P/B（NYSE の30/40/30%）の独立ソートで6ポートフォリオ、時価総額加重（p.4）。
- **上場廃止**：上場廃止した銘柄の価値は、残りの銘柄に再投資したとみなす。
  > "when stocks delist, their market value in the portfolio at delisting is invested in the stocks that remain."（p.7）
- **増資の扱い**：簿価の成長は1株あたりで測るので、増資・自社株買いの影響を除いている。
  > "the growth rate of book equity for the year from t to t+1 is for the stocks allocated to the portfolio at t. This is akin to a per share growth rate which means that it is net of new share issues"（p.8）
- **配当の寄与**：配当込みリターン − 配当なしリターン（p.8）。

---

## 8. この研究での実装との対応

| 項目 | 論文 | 本研究（`profitability_topix_return_anatomy.ipynb`、`profitability_us_return_anatomy.ipynb`） |
|---|---|---|
| ポートフォリオ | サイズ × **P/B** | サイズ × P/B（再現用）と サイズ × **ROE**（本題） |
| サイズの区分 | NYSE 中央値 | 累積時価総額90%まで大型 |
| 簿価 | 1株あたり（増資を除く） | 企業全体の株主資本（TOPIX：`CAPSTTL`、米国：時価総額 × B/P） |
| 配当 | 配当込み − 配当なし で直接計算 | 残差（総リターン − 簿価の成長 − P/B の変化）＝ **配当 ＋ 自社株買い − 増資**（純還元利回り） |
| 追加の分解 | なし | 簿価の成長 ＝ ROE による部分 ＋ 還元・その他 |
| 期間 | 1927〜2006（米国） | 2001〜2024 頃（TOPIX、MSCI 米国） |

---

## 9. 読む順番のガイド（SSRN 版）

| ページ | 内容 | 優先度 |
|---|---|---|
| Abstract | 全体の結論 | ★★★ |
| p.1–3 | 分解の式 (1)(2) と、収束のストーリー | ★★★ |
| p.5–6 | 概念（入れ替えなしの P/B）と動機（P/B が一定ならリターン ＝ 配当 ＋ 簿価の成長） | ★★★ |
| p.7–8 | 推定の詳細（連続複利、上場廃止、増資） | ★★ |
| p.9–11 | 結果：配当、簿価の成長と P/B | ★★ |
| p.12–14 | ドリフトと収束の定義と結果 | ★★★ |
| p.14–15 | まとめ（合理的 vs 行動的） | ★★★ |
| Table 1、Figure 3 | 数値のまとめ | ★★ |
