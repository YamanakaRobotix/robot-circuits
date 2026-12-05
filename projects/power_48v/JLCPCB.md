# power_48v を JLCPCB に発注する

## 1. ファイルを作る

```bash
bash tools/jlcpcb.sh power_48v        # Docker があれば KiCad を入れていなくても動く
```

→ `output/power_48v/power_48v-jlcpcb.zip`（ガーバー 9 枚＋ドリル 2 枚）。ERC・DRC にエラーがあると作らない。
GitHub に push すれば、Actions → Artifacts の **kicad-output** にも同じ zip が入る。

## 2. サイトで選ぶ（https://cart.jlcpcb.com/quote → 「Add gerber file」に zip を上げる）

| 項目 | 選ぶ物 | 理由 |
|---|---|---|
| Base Material | FR-4 | |
| Layers | 2 | |
| Dimensions | 140 × 130 mm（自動で入る） | |
| PCB Qty | 5 | 最小 |
| PCB Thickness | 1.6 mm | |
| PCB Color | 緑 | 安くて早い |
| Surface Finish | HASL（鉛あり）か LeadFree HASL | 手ではんだ付けしやすい |
| **Outer Copper Weight** | **2 oz** | **大電流。1 oz のままだと流せる電流が約 6 割になる** |
| Via Covering | Tented | |
| Remove Mark（Order Number） | Specify a location か、追加料金で Remove | 注文番号がシルクに入る |
| そのほか | 既定のまま | |

部品の実装（PCB Assembly）は頼まない（大きい部品は手ではんだ付け）。

## 3. 基板の値（JLCPCB の 2 層・2 oz で作れる範囲に入っている）

| | この基板 | JLCPCB の下限（2 oz） |
|---|---|---|
| 線の太さ | 0.4 mm 以上 | 0.2 mm |
| すき間 | 0.3 mm 以上（電池の電圧の面は 1.0 mm） | 0.2 mm |
| ビア | 外径 0.8 mm・穴 0.4 mm 以上 | 外径 0.5 mm・穴 0.3 mm |
| 基板の端から銅 | 0.5 mm | 0.3 mm |

下限は注文する前に JLCPCB のページ（Capabilities）で確かめる（変わることがある）。

## 4. いっしょに買う物

`output/power_48v/power_48v-部品表.csv` に全部の部品。とくに注意：

- **ヒューズは 58 V 用**（ふつうの車用 32 V は不可）：ATO 30 A × 2、ミニ 15 A・10 A
- コンデンサー 1000µF **100 V**・低 ESR・直径 18 mm × 4
- 5 V 降圧モジュールは**入力 60 V 以上**
- ブレーキ抵抗 6.8 Ω 200 W（アルミの放熱付き）

## 5. 注文する前に

[README の「発注の前に確かめること」](README.md#発注の前に確かめること) を全部見る。基板は 1 回の注文で 5 枚・数千円かかる。
