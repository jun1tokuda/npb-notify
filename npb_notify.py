"""
npb_notify.py  -  NPB 試合終了通知スクリプト
============================================
スポーツナビ（Yahoo! スポーツ）から本日のNPB試合結果を取得し、
試合が終了したらスマホ（ntfy アプリ）に通知を送ります。

【このスクリプトの流れ】
  1. スポナビのスケジュールページにアクセス
  2. 本日の試合一覧とスコアを取得
  3. 「試合終了」になっている試合を探す
  4. まだ通知していない試合があれば ntfy.sh に通知
  5. 「通知済みリスト」を保存して重複送信を防ぐ
"""

# ============================================================
# ライブラリの読み込み
# ============================================================
# 【IT用語】ライブラリ = 誰かが作った便利な道具箱。
#           import で「この道具箱を使わせてください」と宣言する。

import warnings
# macOS の古い SSL ライブラリに関する無害な警告を非表示にする
warnings.filterwarnings("ignore", category=Warning, module="urllib3")

import requests          # インターネット上のページを取得する道具
import json              # データをファイルに保存・読み込みする道具
import os                # ファイルが存在するか確認などOS操作の道具
from datetime import date
from bs4 import BeautifulSoup  # HTMLを解析（読み解く）道具
# 【IT用語】HTML = ウェブページの文字や構造を記述した言語。
#           BeautifulSoup は HTML の中から必要な情報だけを取り出してくれる。


# ============================================================
# 設定エリア（ここだけ変更すれば使える）
# ============================================================

# 【ntfy.sh とは】
#   スマホに無料でプッシュ通知を送れるサービス。
#   スマホに「ntfy」アプリを入れて、下の NTFY_TOPIC と同じ
#   チャンネル名を購読（フォロー）するだけで通知が届く。
#   ※ チャンネル名は英数字で自分だけがわかる名前にすること。
#      他の人と同じ名前にすると通知が混ざる可能性があります。
NTFY_TOPIC = "tokuchanTV"  # ← ここを自分だけの名前に変える

# 通知済みの試合IDを保存するファイルの場所
# 【IT用語】JSON ファイル = テキストファイルの一種。辞書（辞書型）のような
#           形式でデータを保存できる。例: {"game123": true, "game456": true}
STATE_FILE = os.path.join(os.path.dirname(__file__), "notified_games.json")

# スポナビのスケジュールURL（1軍の試合一覧ページ）
# 【IT用語】URL = ウェブページの住所。ブラウザのアドレスバーに入力するやつ。
SCHEDULE_URL = "https://baseball.yahoo.co.jp/npb/schedule/first/all"

# リクエストのヘッダー設定
# 【IT用語】ヘッダー = データを送るときに一緒に付けるメモ書きのようなもの。
#           ここではスクリプトが「普通のブラウザです」のふりをしている。
#           スクリプトだとわかると一部サイトはアクセスを断ることがあるため。
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )
}


# ============================================================
# 関数の定義
# ============================================================
# 【IT用語】関数（かんすう）= 「命令のまとまり」。
#           def ○○(): と書くと新しい命令を自分で作れる。
#           同じ処理を何度も書かなくていいのでコードがすっきりする。

def load_notified() -> set:
    """
    通知済みの試合IDをファイルから読み込む。
    ファイルがなければ空のセット（空のリスト）を返す。
    
    【IT用語】set（セット）= 重複なしのリスト。
             同じIDを2回追加しても1個しか保存されない。
    """
    if not os.path.exists(STATE_FILE):
        # ファイルがまだない場合は空の set を返す
        return set()
    with open(STATE_FILE, "r", encoding="utf-8") as f:
        # JSON ファイルを読み込んでリストに変換し、set に変える
        data = json.load(f)
        return set(data)


def save_notified(notified: set) -> None:
    """
    通知済みの試合IDをファイルに保存する。
    【IT用語】None = 「返すものは何もない」という意味。
    """
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        # set はそのままでは保存できないのでリストに変換してから保存
        json.dump(list(notified), f, ensure_ascii=False, indent=2)


def fetch_games() -> list:
    """
    スポナビから本日の試合一覧を取得して返す。
    戻り値のリストの各要素は辞書（dict）型：
    {
        "game_id": "2021038812",   # 試合を識別する番号
        "home":    "中日",         # ホームチーム名
        "away":    "阪神",         # アウェイチーム名
        "score_home": "7",         # ホームのスコア
        "score_away": "3",         # アウェイのスコア
        "status":  "試合終了",     # 試合の状態
    }
    
    【IT用語】dict（辞書型）= 「キー: 値」の組み合わせでデータを管理する入れ物。
             例: {"name": "田中", "age": 25}
    """
    today = date.today().strftime("%Y-%m-%d")
    # 【IT用語】strftime = 日付を「2026-05-04」のような文字列に変換する命令

    print(f"[{today}] スポナビにアクセス中...")

    try:
        # 【IT用語】requests.get() = 指定したURLのページをインターネットから取得する命令
        #           ブラウザで URL を開くのと同じことをプログラムでやっている
        response = requests.get(
            SCHEDULE_URL,
            params={"date": today},  # URL に ?date=2026-05-04 を付ける
            headers=HEADERS,
            timeout=15,              # 15秒待ってもつながらなければあきらめる
        )
        # 【IT用語】timeout = 「何秒まで待つか」の設定。
        #           ネットが不安定なときに永遠に待ち続けないための安全装置。

        response.raise_for_status()
        # 【IT用語】raise_for_status() = サーバーがエラーを返したとき
        #           （404 Not Found や 500 など）に例外（エラー）を発生させる。

    except requests.RequestException as e:
        # 【IT用語】例外（exception）= プログラムが予期しない状況に出会ったときの「緊急停止信号」
        #           except でキャッチ（受け取り）して、クラッシュせず処理を続けられる
        print(f"  ネットワークエラー: {e}")
        return []

    # BeautifulSoup で HTML を解析する
    # 【IT用語】解析（かいせき）= ゴチャゴチャした HTML テキストを
    #           「どこがタイトル？どこがスコア？」と理解できる形に整理すること
    soup = BeautifulSoup(response.text, "html.parser")

    # 試合カードを全部見つける
    # 【IT用語】クラス（class）= HTML 要素に付けるラベル名。
    #           CSS でデザインを指定したり、プログラムで要素を探すのに使う。
    game_items = soup.find_all("li", class_="bb-score__item")
    print(f"  本日の試合数: {len(game_items)} 件")

    games = []

    for item in game_items:
        # --- 試合URLから game_id を取り出す ---
        link_tag = item.find("a", class_="bb-score__content")
        if not link_tag:
            continue  # リンクがなければスキップ

        href = link_tag.get("href", "")
        # href の例: "/npb/game/2021038812/index"
        # split("/") で分割すると ["", "npb", "game", "2021038812", "index"]
        parts = href.strip("/").split("/")
        game_id = parts[2] if len(parts) >= 3 else href  # 3番目の要素が ID

        # --- チーム名を取り出す ---
        home_tag = item.find("p", class_=lambda c: c and "bb-score__homeLogo" in c)
        away_tag = item.find("p", class_=lambda c: c and "bb-score__awayLogo" in c)
        home = home_tag.get_text(strip=True) if home_tag else "不明"
        away = away_tag.get_text(strip=True) if away_tag else "不明"

        # --- スコアを取り出す ---
        score_left  = item.find("span", class_="bb-score__score--left")
        score_right = item.find("span", class_="bb-score__score--right")
        s_home = score_left.get_text(strip=True)  if score_left  else "-"
        s_away = score_right.get_text(strip=True) if score_right else "-"

        # --- 試合のステータス（状態）を取り出す ---
        # 例: "試合終了" / "3回表" / "14:00"（試合前）
        status_tag = item.find("p", class_="bb-score__link")
        status = status_tag.get_text(strip=True) if status_tag else ""

        games.append({
            "game_id":    game_id,
            "home":       home,
            "away":       away,
            "score_home": s_home,
            "score_away": s_away,
            "status":     status,
        })

        print(f"  取得: {home} {s_home} - {s_away} {away}  [{status}]")

    return games


def send_notification(home: str, away: str, s_home: str, s_away: str) -> None:
    """
    ntfy.sh に通知を送る。
    
    【ntfy.sh の仕組み】
      ntfy.sh/{チャンネル名} という URL に向けて
      メッセージを POST（送信）するだけでスマホに通知が届く。
    
    【IT用語】POST = データを「送る」通信方法の一種。
             GET がページを「もらう」のに対し、POST はサーバーに「送る」。
    """
    # 勝敗を判定
    try:
        home_int = int(s_home)
        away_int = int(s_away)
        if home_int > away_int:
            result = f"{home} の勝ち"
        elif away_int > home_int:
            result = f"{away} の勝ち"
        else:
            result = "引き分け"
    except ValueError:
        # スコアが数字でない場合（雨天中止など）
        result = "結果不明"

    title   = f"試合終了: {home} vs {away}"
    message = f"{home} {s_home} - {s_away} {away}\n{result}"

    print(f"  通知送信中: {title}")
    print(f"  内容: {message}")

    try:
        resp = requests.post(
            f"https://ntfy.sh/{NTFY_TOPIC}",
            data=message.encode("utf-8"),
            headers={
                "Title":    title.encode("utf-8"),
                "Priority": "default",
                "Tags":     "baseball",
                # 【IT用語】encode("utf-8") = 日本語を送れるよう文字コードを変換する処理。
                #           コンピュータは文字を数字で管理しており、その変換ルールが文字コード。
            },
            timeout=10,
        )
        if resp.status_code == 200:
            print(f"  通知成功！")
        else:
            print(f"  通知失敗: HTTP {resp.status_code}")
    except requests.RequestException as e:
        print(f"  通知エラー: {e}")


# ============================================================
# メイン処理
# ============================================================
# 【IT用語】メイン処理 = プログラムの「本体」。
#           上で定義した関数を呼び出して実際に動かす部分。

def main() -> None:
    print("=" * 50)
    print("NPB 試合終了通知スクリプト 開始")
    print("=" * 50)

    # 1. 通知済みリストを読み込む
    notified = load_notified()
    print(f"通知済み試合数: {len(notified)} 件")

    # 2. スポナビから本日の試合を取得
    games = fetch_games()
    if not games:
        print("本日の試合が取得できませんでした。終了します。")
        return

    # 3. 試合終了した試合をチェック
    new_notifications = 0
    for game in games:
        game_id = game["game_id"]
        status  = game["status"]

        # 「試合終了」かつ「まだ通知していない」試合だけ処理する
        if status == "試合終了" and game_id not in notified:
            print(f"\n新しく終了した試合を検出: {game['home']} vs {game['away']}")

            # 4. 通知を送る
            send_notification(
                game["home"],
                game["away"],
                game["score_home"],
                game["score_away"],
            )

            # 5. 通知済みリストに追加
            notified.add(game_id)
            new_notifications += 1

    # 6. 通知済みリストを保存（次回実行時に重複送信しないため）
    save_notified(notified)

    if new_notifications == 0:
        print("\n新たに終了した試合はありませんでした。")
    else:
        print(f"\n{new_notifications} 件の試合終了通知を送りました。")

    print("=" * 50)
    print("スクリプト終了")
    print("=" * 50)


# ============================================================
# スクリプト実行時のエントリーポイント
# ============================================================
# 【IT用語】if __name__ == "__main__": = 
#           「このファイルを直接実行したときだけ main() を呼ぶ」という決まり文句。
#           他のファイルからこのファイルを読み込んだときは実行しない。

if __name__ == "__main__":
    main()
