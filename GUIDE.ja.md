# Sunao Brain v4｜記憶を分けるのは適用範囲だけ

macOS / Linux、Python 3.9 以上（sqlite3 を含む）、標準の ~/.codex が対象。展開先で次を実行して新しいチャットを開く。

```sh
python3 test.py -v
python3 install.py
~/.codex/sunao-brain/brain index
```

## 一つの記憶に適用範囲は一つ

複数の事実は分け、上から最初に当てはまる範囲を選ぶ。たとえば「普段はBlenderが好きだが、今回のゲームにはGodotを使う」は、本人の好みと案件の決定を分ける。

| 順 | 条件 | 範囲 |
|---|---|---|
| 1 | 今回限り | Session：現在の会話のみ。Brainへの永続保存は不可 |
| 2 | 案件や顧客に依存する、または判断に迷う | Project：Gitルート、現在のフォルダ、または指定した案件名 |
| 3 | 本人の継続的な好みや判断基準 | Personal：本人の全案件で検索可能 |
| 4 | 案件に依存せず再利用できる知識 | Universal：本人の全案件で検索可能。属性を1つ以上指定 |

共有とは同じ利用者の別案件から検索可能になること。外部公開ではない。保存提案は1回の仕事につき最大1件。明示的な保存依頼か確認への同意が必要で、無回答なら保存しない。確認IDは内容の変更を検出するが、本人認証ではない。

## 分類と検索

対象 subject、作業 action、道具 tool、目的 purpose、制約 constraint、種類 type の値は自由。異なる軸はAND、同じ軸の複数値はOR。8分野の固定辞書は使わない。属性は検索の手掛かりで、共有範囲を変更しない。

```sh
B=~/.codex/sunao-brain/brain
"$B" --universal propose knowledge mesh-check VERIFIED '検証例' '出力前にメッシュの法線を確認する。' --summary '出力前の検査' --facet subject=メッシュ --facet tool=Blender --signal explicit
# 同意が得られたら propose を reflect に変更し、末尾に --approved 確認ID を付ける
"$B" find 法線 --facet tool=Blender
"$B" find スマホ --expand 描画負荷 --expand 軽量化
"$B" show ID
"$B" show ID --evidence
```

Codex が文脈に合わせて検索語や関連語を選ぶ。CLI は部分一致と属性で絞り、find は要約と属性だけを返す。本文は show、根拠は show --evidence。旧 recall は本文を直接返す。標準では最大5件・3,000文字。該当なしでもよい。意味ベクトル検索ではない。検索語を変えるか、属性を減らすと候補が広がる。

明示的な評価には feedback ID useful / irrelevant / neutral を使用する。現在の版の順位が拮抗した場合のみ反映する。勝手に削除しない。

## 引き継ぎと注意点

- Markdownが原本。旧版は書き換えない。global は Personal、旧共有メモは Universal で従来のタグ制約を維持。旧共有メモの検索・表示には --tag で一致するタグを明示する。旧案件はそのまま。従来の8分類の辞書は参照しない。
- 保存場所は ~/.codex/sunao-brain/ 。SQLiteは本文を含む平文の検索用コピー。index で再構築できる。評価は別ファイル。検索はアクセス制御ではない。コマンド、バックアップ、モデルの入力に情報が残るため、秘密情報は渡さない。
- 既定の期限は確認済み90日、暫定30日、仮説7日。仮説・期限切れ・アーカイブ済みは通常検索から除外する。meditate で棚卸し、history で履歴確認、restore で復元。ruminate は明示依頼時のみ過去の会話を案件横断で検索する。
- 停止は python3 install.py --disable。記憶は残る。更新時は [モデル評価ガイド](EVALS.md) を参照。
