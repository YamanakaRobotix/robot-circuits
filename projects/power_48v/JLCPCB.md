# power_48v を JLCPCB に発注する（v0.9：55 × 75 mm・小さい部品の取り付けも頼む）

**いちばん安い設定で通るように作ってある**：55 × 75 mm（100 × 100 mm 以内）・2 層・銅 1 oz・緑・HASL・5 枚。この組み合わせは JLCPCB の特価（基板代が数ドル）の枠に入る。値段と送料は、注文の画面の表示で確かめる（変わる）。

## 1. ファイルを作る

```bash
bash tools/jlcpcb.sh power_48v        # Docker があれば KiCad を入れていなくても動く
```

→ **`projects/power_48v/発注/power_48v-v0.9-gerber-JLCPCB.zip`**（ガーバー 9 枚＋ドリル 2 枚。GitHub にも入っている。zip のまま上げる。名前は半角の英数字だけにしてある：JLCPCB は日本語の名前を受け付けない）。同じ物が `output/power_48v/power_48v-jlcpcb.zip` にもできる。ERC・DRC にエラーがあると作らない。
GitHub に push すれば、Actions → Artifacts の **kicad-output** にも同じ zip が入る（PC が無くても、スマホで落として発注できる）。

## 2. サイトで選ぶ（https://cart.jlcpcb.com/quote → 「Add gerber file」に zip を上げる）

| 項目 | 選ぶ物 | 理由 |
|---|---|---|
| Base Material | FR-4 | |
| Layers | 2 | |
| Dimensions | 54.9 × 74.9 mm くらい（自動で入る） | 組み立てを頼むと端に持ち手が足されて 10 mm 大きく表示されることがある。**100 × 100 mm を超えていたら教えて** |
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
| PCB Assembly | **頼む**（下の 2.5） | 抵抗 4 個と LED 4 個（表面実装）を付けてもらう |
| Stencil | 頼まない | 取り付けを頼むなら要らない |

## 2.5 部品の取り付け（PCB Assembly。安いほうの Economic）

| 画面 | 上げる物・選ぶ物 |
|---|---|
| PCBA Type | **Economic** |
| Assembly Side | **Top Side**（部品は全部 表） |
| PCBA Qty | 2 枚でもよい（残りは基板だけ） |
| Add BOM File | `power_48v-v0.9-BOM-JLCPCB.csv`（2 種類・8 個：47k 0805 C17713・緑 LED 0805 C2297。どちらもベーシック） |
| Add CPL File | `power_48v-v0.9-CPL-JLCPCB.csv` |

- 部品を置いた絵の画面で、**LED（D2・D7〜D9）の向きを目で確かめる**
- 見積もりで「Extended components fee」が 0 か見る。v0.8（17 種類・28 個）は合計 16.39 ドルだった（基板 2.00 ＋ PCBA 14.39。2026-12-06）。v0.9 は部品が減るぶん少し安いはず（未確認）
- 取り付けを頼まず、基板だけ（約 2 ドル）にして LED と抵抗を自分で付けることもできる（0805 は小さいので、慣れていなければ頼むほうが楽）
- 自分で付ける物（足つき）は [買い物リスト.md](買い物リスト.md)

送り方は、いちばん安い物（OCS NEP・Global Standard Direct Line など）を選ぶ。急ぐなら DHL（高い）。

## 3. 基板の値（JLCPCB の 2 層・1 oz で作れる範囲に入っている）

| | この基板 | JLCPCB の下限（1 oz・目安） |
|---|---|---|
| 大きさ | 54.8 × 74.8 mm | 100 × 100 mm までが特価（組み立ての持ち手 ＋10 mm を足しても入る） |
| 線の太さ | 0.4 mm 以上 | 0.127 mm |
| すき間 | 0.3 mm 以上（電池の電圧の面は 1.0 mm） | 0.127 mm |
| 穴 | 0.4〜4.5 mm（ビアは穴 0.4 mm） | 0.3 mm から |
| 基板の端から銅 | 0.4 mm | 0.3 mm |
| 取り付け穴 | 3.2 mm × 4（M3。角から 4 mm） | |

下限は注文する前に JLCPCB のページ（Capabilities）で確かめる（変わることがある）。

## 4. いっしょに買う物

[買い物リスト.md](買い物リスト.md)。とくに：**12S で使うなら、ヒューズは 58 V 用**（ふつうの車用 32 V は 6S まで）。XT60 は「基板用・縦」（XT60-F × 4・XT60-M × 1）。

## 5. 注文する前に

上げたあとの画面の絵（表・裏）で、外形・穴・文字がおかしくないか見る。**発注はユーザーが目で確かめてから**。
