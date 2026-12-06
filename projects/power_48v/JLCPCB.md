# power_48v を JLCPCB に発注する（v0.4）

**いちばん安い設定で通るように作ってある**：100 × 100 mm 以内・2 層・銅 1 oz・緑・HASL・5 枚。この組み合わせは JLCPCB の特価（基板代が数ドル）の枠に入る。値段と送料は、注文の画面の表示で確かめる（変わる）。

## 1. ファイルを作る

```bash
bash tools/jlcpcb.sh power_48v        # Docker があれば KiCad を入れていなくても動く
```

→ **`projects/power_48v/発注/power_48v-v0.4-gerber-JLCPCB.zip`**（ガーバー 9 枚＋ドリル 2 枚。GitHub にも入っている。中身の説明は [発注/読んでね.md](発注/読んでね.md)）。同じ物が `output/power_48v/power_48v-jlcpcb.zip` にもできる。ERC・DRC にエラーがあると作らない。
GitHub に push すれば、Actions → Artifacts の **kicad-output** にも同じ zip が入る（PC が無くても、スマホで落として発注できる）。

## 2. サイトで選ぶ（https://cart.jlcpcb.com/quote → 「Add gerber file」に zip を上げる）

| 項目 | 選ぶ物 | 理由 |
|---|---|---|
| Base Material | FR-4 | |
| Layers | 2 | |
| Dimensions | 99.9 × 99.9 mm くらい（自動で入る） | **100 × 100 mm を超えると値段が上がる** → 超えて表示されたら注文しない |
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
| Min via hole size/diameter | 0.3 mm/(0.4/0.45 mm) | 既定（この基板にビアは無い） |
| Board Outline Tolerance | ±0.2 mm (Regular) | 既定 |
| Confirm Production file | No | 既定（Yes は無料だが、確認のぶん遅くなる） |
| Mark on PCB（Remove Mark） | **Order Number (Specify Position)** か既定 | 既定だと注文番号がシルクのどこかに入る。Remove は追加料金 |
| Electrical Test | Flying Probe Fully Test | 既定（無料） |
| Gold Fingers・Castellated Holes・Edge Plating | No | |
| PCB Assembly・Stencil | **頼まない** | 全部リード部品を手ではんだ付け |

送り方は、いちばん安い物（OCS NEP・Global Standard Direct Line など）を選ぶ。急ぐなら DHL（高い）。

## 3. 基板の値（JLCPCB の 2 層・1 oz で作れる範囲に入っている）

| | この基板 | JLCPCB の下限（1 oz・目安） |
|---|---|---|
| 大きさ | 99.8 × 99.8 mm | 100 × 100 mm までが特価 |
| 線の太さ | 0.4 mm 以上 | 0.127 mm |
| すき間 | 0.3 mm 以上（電池の電圧の面は 1.0 mm） | 0.127 mm |
| 穴 | 0.6〜4.5 mm（ビアは無い） | 0.3 mm から |
| 基板の端から銅 | 0.4 mm | 0.3 mm |
| 取り付け穴 | 3.2 mm × 4（M3。角から 4 mm） | |

下限は注文する前に JLCPCB のページ（Capabilities）で確かめる（変わることがある）。

## 4. いっしょに買う物

`output/power_48v/power_48v-部品表.csv` に全部の部品（[README の部品の表](README.md#部品全部リード部品数と型は-output-の部品表-csv)）。とくに注意：

- **12S で使うなら、ヒューズは 58 V 用**（ふつうの車用 32 V は 6S まで）：ATO 30 A × 2、ミニ 10 A
- コンデンサー 1000µF・**63 V 以上**・低 ESR・直径 18 mm × 4
- 5 V 降圧モジュールは、12S なら**入力 60 V 以上**
- ブレーキ抵抗：6S は 3.3 Ω 100 W 以上、12S は 6.8 Ω 200 W 以上（アルミの放熱付き）
- XT60 は「基板用・縦」（XT60-F・XT60-M）、XT90 は「基板用・横」（XT90PW-M）

## 5. 注文する前に

[README の「発注の前に確かめること」](README.md#発注の前に確かめること) を全部見る。**発注はユーザーが目で確かめてから**。
