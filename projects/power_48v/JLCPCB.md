# power_48v を JLCPCB に発注する（v0.8：80 × 75 mm・部品の取り付けも頼む）

**いちばん安い設定で通るように作ってある**：80 × 75 mm（100 × 100 mm 以内）・2 層・銅 1 oz・緑・HASL・5 枚。この組み合わせは JLCPCB の特価（基板代が数ドル）の枠に入る。値段と送料は、注文の画面の表示で確かめる（変わる）。

## 1. ファイルを作る

```bash
bash tools/jlcpcb.sh power_48v        # Docker があれば KiCad を入れていなくても動く
```

→ **`projects/power_48v/発注/power_48v-v0.8-gerber-JLCPCB.zip`**（ガーバー 9 枚＋ドリル 2 枚。GitHub にも入っている。zip のまま上げる。名前は半角の英数字だけにしてある：JLCPCB は日本語の名前を受け付けない）。同じ物が `output/power_48v/power_48v-jlcpcb.zip` にもできる。ERC・DRC にエラーがあると作らない。
GitHub に push すれば、Actions → Artifacts の **kicad-output** にも同じ zip が入る（PC が無くても、スマホで落として発注できる）。

## 2. サイトで選ぶ（https://cart.jlcpcb.com/quote → 「Add gerber file」に zip を上げる）

| 項目 | 選ぶ物 | 理由 |
|---|---|---|
| Base Material | FR-4 | |
| Layers | 2 | |
| Dimensions | 79.9 × 74.9 mm くらい（自動で入る） | 組み立てを頼むと JLCPCB が端に 5 mm の持ち手（エッジ レール）を 2 本足して 10 mm 大きく表示する（v0.6 は 99.8 → 109.8 mm になって特価の枠を出た。v0.8 は足されても 100 mm 以内）。**100 × 100 mm を超えて表示されたら注文しない** |
| PCB Qty | 5 | 最小 |
| Product Type | Industrial/Consumer electronics | |
| Different Design | 1 | |
| Delivery Format | Single PCB | |
| PCB Thickness | 1.6 mm | 既定 |
| PCB Color | **Green** | いちばん安くて早い（ほかの色は高い・遅いことがある） |
| Silkscreen | White | |
| Surface Finish | **HASL(with lead)** | いちばん安い・手ではんだ付けしやすい（鉛なしがよければ LeadFree HASL。少し高い） |
| **Outer Copper Weight** | **1 oz** | 既定。連続 30 A までの設計。もっと流すなら 2 oz（同じデータ。高くなる） |
| Via Covering | Tented | 既定 |
| Min via hole size/diameter | 0.3 mm/(0.4/0.45 mm) | 既定（0.4 mm の穴のビアがある） |
| Board Outline Tolerance | ±0.2 mm (Regular) | 既定 |
| Confirm Production file | No | 既定（Yes は無料だが、確認のぶん遅くなる） |
| Mark on PCB（Remove Mark） | **Order Number (Specify Position)** か既定 | 既定だと注文番号がシルクのどこかに入る。Remove は追加料金 |
| Electrical Test | Flying Probe Fully Test | 既定（無料） |
| Gold Fingers・Castellated Holes・Edge Plating | No | |
| PCB Assembly | **頼む**（下の 2.5） | 小さい部品（表面実装 28 個）と、在庫のある足つきの部品を付けてもらう |
| Stencil | 頼まない | 取り付けを頼むなら要らない |

## 2.5 部品の取り付け（PCB Assembly。安いほうの Economic で、表面実装の 28 個だけ頼む）

2026-12-06 に見積もった：足つきの FET も頼む Standard は 5 枚で 112 ドル（設定料金 25.75・フィーダー 27.90・ステンシル 8.27・部品 34.92 のうち FET が約 30）。高いので、**表面実装だけを Economic で頼み、足つきの部品は全部自分で付ける**ことにした（ユーザー）。

| 画面 | 上げる物・選ぶ物 |
|---|---|
| PCBA Type | **Economic** |
| Assembly Side | **Top Side**（部品は全部 表） |
| PCBA Qty | 2 枚でもよい（残りは基板だけ） |
| Add BOM File | `power_48v-v0.8-BOM-JLCPCB.csv`（表面実装の 17 種類・28 個だけ。LCSC の番号入り） |
| Add CPL File | `power_48v-v0.8-CPL-JLCPCB.csv` |

- **v0.8 の見積もり（2026-12-06、ユーザーの画面）**：合計 16.39 ドル＝基板 2.00 ＋ エコノミック PCBA 14.39（設定 8.24・ステンシル 1.55・部品 17 種類 3.04・SMT 0.65・窒素リフロー 0.91）。拡張の手数料の行は無し。送料は別
- **BOM の部品は全部、追加料金のかからない物**（v0.8）：ベーシック 12 種類＋「優先」（Preferred Extended）5 種類（D1 C19077410・D3 C41411761・D4 C18199190・R8/R19 330k C17629・R9 16k C17490）。2026-12-06 にベーシック・優先の一覧で確かめた。照合の画面の「Lib Type」が Extended でも、優先の品なら拡張の手数料は付かないはず（**見積もりの「Extended components fee」が 0 か見る**。付いていたら教えて）。**在庫は変わる**ので、「不足」と出た行は 🔍 で同じ値・同じ大きさのベーシックに替える
- 部品を置いた絵の画面で、**向きを目で確かめる**：LED（D2・D5・D7〜D9）・ダイオード（D1・D3・D4）・IC（U1 の 1 番の印・U2）
- 買う物の一覧と値段の目安は [買い物リスト.md](買い物リスト.md)
- **自分で付ける物**（足つき。はんだごてで付けやすい）：FET × 3（IRFB4110 × 2・IRLB4030 × 1）・1000µF × 4・ヒューズ台 × 3・XT60 × 6・JST XH 2 ピン・4 ピン・ピンヘッダー・47 Ω 3 W

送り方は、いちばん安い物（OCS NEP・Global Standard Direct Line など）を選ぶ。急ぐなら DHL（高い）。

## 3. 基板の値（JLCPCB の 2 層・1 oz で作れる範囲に入っている）

| | この基板 | JLCPCB の下限（1 oz・目安） |
|---|---|---|
| 大きさ | 79.8 × 74.8 mm | 100 × 100 mm までが特価（組み立ての持ち手 ＋10 mm を足しても入る） |
| 線の太さ | 0.4 mm 以上 | 0.127 mm |
| すき間 | 0.3 mm 以上（電池の電圧の面は 1.0 mm） | 0.127 mm |
| 穴 | 0.4〜4.5 mm（ビアは穴 0.4 mm） | 0.3 mm から |
| 基板の端から銅 | 0.4 mm | 0.3 mm |
| 取り付け穴 | 3.2 mm × 4（M3。角から 4 mm） | |

下限は注文する前に JLCPCB のページ（Capabilities）で確かめる（変わることがある）。

## 4. いっしょに買う物

取り付けを頼んでも、次の物は別に買う（基板に載らない物・JLCPCB に在庫が無かった物）。部品の表は [README](README.md)。とくに注意：

- **12S で使うなら、ヒューズは 58 V 用**（ふつうの車用 32 V は 6S まで）：ATO 30 A × 2、ミニ 10 A
- コンデンサー 1000µF・**63 V 以上**・低 ESR・直径 18 mm × 4
- 5 V 降圧モジュールは、12S なら**入力 60 V 以上**
- ブレーキ抵抗：6S は 3.3 Ω 100 W 以上、12S は 6.8 Ω 200 W 以上（アルミの放熱付き）
- XT60 は「基板用・縦」（XT60-F × 5・XT60-M × 1）

## 5. 注文する前に

[README の「発注の前に確かめること」](README.md#発注の前に確かめること) を全部見る。**発注はユーザーが目で確かめてから**。
