# NPB 試合終了通知ツール

スポーツナビから NPB の試合結果を取得し、試合終了時にスマホへプッシュ通知を送るツールです。

## 必要なもの

- Mac（macOS）
- Python 3.9 以上（最初から入っています）
- スマホ（iOS / Android）に **ntfy** アプリをインストール

---

## セットアップ手順

### ステップ 1：ntfy アプリの準備

1. スマホで「**ntfy**」アプリをインストール
   - iPhone: App Store で検索
   - Android: Google Play で検索

2. アプリを開いて「+」ボタンを押す

3. チャンネル名を入力する
   - 例: `my-npb-2026-tanaka123`（英数字で自分だけの名前）
   - **他の人と同じ名前にすると通知が混ざるので注意**

### ステップ 2：スクリプトの設定

`npb_notify.py` をテキストエディタで開いて、チャンネル名を変更します。

```python
NTFY_TOPIC = "my-npb-2026-xxxxxxxxx"  # ← ここをステップ1で決めた名前に変える
```

### ステップ 3：動作確認（手動実行）

ターミナルを開いて以下を実行：

```bash
cd ~/npb-notify
python3 npb_notify.py
```

以下のように表示されれば成功です：

```
==================================================
NPB 試合終了通知スクリプト 開始
==================================================
通知済み試合数: 0 件
[2026-05-04] スポナビにアクセス中...
  本日の試合数: 6 件
  取得: 中日 7 - 3 阪神  [試合終了]
  ...
```

### ステップ 4：自動実行の設定（5分おき）

ターミナルで以下を順番に実行：

```bash
# 1. 設定ファイルを正しい場所にコピー
cp ~/npb-notify/com.npb.notify.plist ~/Library/LaunchAgents/

# 2. macOS に「このジョブを管理してください」と登録する
launchctl load ~/Library/LaunchAgents/com.npb.notify.plist

# 3. 登録されたか確認
launchctl list | grep npb
```

`com.npb.notify` が表示されれば登録成功です。

### 自動実行を止めたいとき

```bash
launchctl unload ~/Library/LaunchAgents/com.npb.notify.plist
```

---

## ログの確認方法

スクリプトが正常に動いているか確認したいときは：

```bash
# 最新の実行ログを見る
tail -30 ~/npb-notify/npb_notify.log

# エラーが出ていないか確認
cat ~/npb-notify/npb_notify_error.log
```

---

## ファイル構成

```
npb-notify/
├── npb_notify.py             # メインスクリプト（ここを読もう）
├── requirements.txt          # 必要なライブラリの一覧
├── com.npb.notify.plist      # 自動実行の設定ファイル
├── README.md                 # このファイル
├── notified_games.json       # 通知済み試合ID（自動生成）
├── npb_notify.log            # 実行ログ（自動生成）
└── npb_notify_error.log      # エラーログ（自動生成）
```

---

## よくある質問

**Q. 通知が届かない**
- ntfy アプリで正しいチャンネル名を購読しているか確認
- `npb_notify.py` の `NTFY_TOPIC` と一致しているか確認
- まず手動実行して動作確認すること

**Q. 「試合終了」なのに通知が来ない**
- `notified_games.json` を削除して再実行すると通知履歴がリセットされる

**Q. スクレイピングって何？**
- ウェブサイトの画面に表示されている情報をプログラムで自動収集すること。
- 人間がブラウザで見るのと同じ情報をプログラムが読み取るイメージ。
- スポナビの利用規約の範囲内で、過度なアクセスは避けてください。
