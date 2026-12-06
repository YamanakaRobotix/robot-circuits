# robot-circuits

ロボットの回路・基板（KiCad）。回路図・基板・部品の置き場。

ほかの作った物：**[作った物の一覧](https://yamanakarobotix.github.io/)**

## 基板の一覧

| 基板 | 状態 | 何をする |
|---|---|---|
| [power_48v](projects/power_48v/) | v0.6：6S〜12S・100 × 100 mm・銅 1 oz・小さい部品は表面実装（取り付けも JLCPCB に頼む）・M3 の穴 × 4（ERC・DRC エラー 0）。発注の前に人の目で確かめる（[JLCPCB の手順](projects/power_48v/JLCPCB.md)） |

## 始め方

1. **KiCad 10** を入れる：https://www.kicad.org/download/ （Windows なら `winget install KiCad.KiCad`）
2. このリポジトリを取ってくる：GitHub Desktop か `git clone https://github.com/YamanakaRobotix/robot-circuits`
3. 新しい基板を作る（Git Bash・WSL・Linux のターミナルで）：
   ```bash
   bash new_board.sh esp32_turret
   ```
   → `projects/esp32_turret/esp32_turret.kicad_pro` を KiCad で開く
4. 回路図 → 基板 → DRC → 保存して push。**push すると GitHub が自動で検査して、回路図の PDF・JLCPCB に出す zip（ガーバー）・部品表を作る**（Actions → Artifacts）

## 中身

```
robot-circuits/
├ projects/            基板ごとのフォルダー（1 基板 = 1 フォルダー）
│  └ _template/        ひな形（設計ルール・共通ライブラリの設定入り）
├ lib/
│  ├ robot.kicad_sym   共通のシンボル
│  ├ robot.pretty/     共通のフットプリント
│  └ 3dmodels/         3D のモデル
├ docs/
│  ├ 決まり.md         名前・部品・安全の決まり
│  └ 発注.md           基板を発注する手順と設計ルール
├ new_board.sh         ひな形から新しい基板を作る
├ tools/               回路図・基板を作るスクリプト（gen_power_48v.py）・JLCPCB に出す zip を作る（jlcpcb.sh）
└ .github/workflows/check.yml   push のたびに ERC・DRC・PDF・ガーバー・部品表
```

## 作る予定の基板（候補）

- ESP32 の砲台（サーボ・レーザー）
- IMU（BNO055）の ESP32
- VESC まわりの配線（非常停止スイッチ）

配線の途中の基板には `WIP` というファイルを置く（CI は DRC で止めない）。配線が終わったら消す。
