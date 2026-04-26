[![header](https://capsule-render.vercel.app/api?type=rect&height=200&fontSize=60&width=800&desc=Terminal%20Session%20Recorder%20%2B%20Full-Text%20Search&descAlignY=62&fontAlignY=42&color=1a1a2e:16213e&textColor=ffffff&section=header)](https://github.com/izag8216/termlog)

<img src="docs/header.svg" alt="termlog ターミナルセッションレコーダー" width="800"/>

# termlog

[![Python Version](https://img.shields.io/badge/Python-3.8%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![License](https://img.shields.io/badge/License-MIT-yellow?style=for-the-badge&logo=law&logoColor=white)](LICENSE)

> ターミナルセッションレコーダー + 全文検索。もうコマンドの出力を失わない。

**問題:** ターミナル履歴はコマンドのみ保存し、出力は保存されない。3日前のエラーメッセージを検索したい場合、コマンドを再実行するしかない。

**解決策:** `termlog`はターミナルセッション（コマンド+出力）をローカルSQLiteデータベースに全文検索可能な形で保存。過去のすべてのセッションを瞬時に検索。

## 機能

- **録画** ターミナルセッションをコマンド+出力付きで録画
- **検索** 全セッションを全文クエリで検索
- **再生** 設定可能な速度で過去セッションを再生
- **ブックマーク** 重要なコマンドを即座にブックマーク
- **時間フィルタ** -- 7日前、24時間前などで検索
- **ローカル完結** -- クラウド不要、アカウント不要、データは常にローカル

## インストール

```bash
pip install termlog
```

またはソースからインストール:

```bash
git clone https://github.com/izag8216/termlog.git
cd termlog
pip install -e .
```

## クイックスタート

### セッションを録画

```bash
termlog record --session debug-postgres
```

通常通りコマンドを入力。`exit`またはCtrl+Dで終了。

### セッションを検索

```bash
# エラーメッセージのすべてのインスタンスを検索
termlog search "ERROR: connection refused"

# 過去7日間のみ検索
termlog search "python" --last 7d

# 特定のセッションを検索
termlog search "git push" --session project-setup
```

### セッションを再生

```bash
# 通常速度で再生
termlog replay debug-postgres

# 2倍速で再生
termlog replay debug-postgres --speed 2
```

### コマンドをブックマーク

```bash
termlog bookmark --session debug-postgres --command 42
```

### セッション一覧と管理

```bash
# 完了したセッション一覧
termlog list

# 録画中のものを含む一覧
termlog list --all

# セッションを削除
termlog delete old-session
```

## コマンド

| コマンド | 説明 |
|---------|------|
| `termlog record [--session NAME]` | セッションの録画を開始 |
| `termlog search QUERY [--last N] [--session NAME] [--limit N]` | セッションを検索 |
| `termlog replay SESSION [--speed N]` | セッションを再生 |
| `termlog bookmark --session SESSION --command N` | コマンドをブックマーク |
| `termlog list [--all]` | 録画済みセッション一覧 |
| `termlog delete SESSION` | セッションを削除 |
| `termlog init` | データベースを初期化 |

## 仕組み

`termlog`はビルトインの`script`コマンドの概念を活用してシェルセッションを録画しますが、すべてをローカルSQLiteデータベースにFTS5全文検索インデックスと共に保存します。

データは`~/.termlog/sessions.db`に保存されます。

## ライセンス

MITライセンス - 詳細は[LICENSE](LICENSE)をご覧ください。

---

Made with by izag8216
