# Bookshelf

個人向け蔵書管理Webアプリケーション

## 開発背景

所有する書籍が増えるにつれて、読書状況の把握や
同じ書籍の重複購入防止が難しくなったことから、
蔵書情報を一元管理するアプリケーションを開発しました。

また、読了した書籍の感想や要約を記録することで、
読書から得た知識を蓄積できるようにしました。

## 主な機能

- 書籍の登録・閲覧・編集・削除
- 書籍名・著者名による検索
- 読書状況による絞り込み
- 重複登録時の警告
- 感想・要約・読了日の記録
- 表紙画像のアップロード・変更・削除
- 蔵書数・積読数・読了率の可視化
- レスポンシブデザイン

## 使用技術

| 分類 | 技術 |
|---|---|
| フロントエンド | HTML / CSS / JavaScript |
| バックエンド | Python / Flask |
| データベース | SQLite |
| テンプレートエンジン | Jinja2 |
| 画像処理 | Pillow |
| テスト | pytest |
| コンテナ | Docker / Docker Compose |
| バージョン管理 | Git / GitHub |

## システム構成

```text
Web Browser
    |
    | HTTP
    v
Docker Container
    |
    |-- Flask / Jinja2
    |
    |-- SQLite ---- Docker Volume
    |
    |-- Cover Images ---- Docker Volume
```

## 設計上の工夫

- SQLのプレースホルダによる安全なクエリの実行
- 共通テンプレートによるUIの一元管理
- 画像削除処理の共通化
- Pillowによる画像の検証・縮小
- 環境変数によるデータベース保存先の切り替え
- テスト用データベースの分離
- Docker Volumeによるデータの永続化

## 起動方法

Docker Desktopなど、Dockerが利用可能な環境で、
リポジトリを取得して以下を実行します。

```bash
docker compose up --build -d
```

ブラウザからアクセスします。

http://127.0.0.1:5000

終了する場合：

```bash
docker compose down
```

## 自動テスト

Pythonの仮想環境を有効化して実行します。

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -v
```

## 今後の開発予定

- ユーザー認証・アカウント管理
- 外部APIによる書籍情報の取得
- GitHub ActionsによるCI/CD
- AWSへのデプロイ

## 開発について

生成AIを学習・開発支援ツールとして活用し、
要件定義、設計、実装、動作確認、テスト、コンテナ化
他ユーザーへの配布まで取り組みました。

現在はローカル利用を想定しており、
インターネットへの本番公開には対応していません。

## スクリーンショット


![画像1](docs/images/bookshelf_image1.png)

![画像2](docs/images/dashboard_image2.png)

![画像3](docs/images/dashboard_image3.png)

![画像4](docs/images/dashboard_image4.png)