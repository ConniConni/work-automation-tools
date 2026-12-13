# 自走用ガイド：設定ファイル駆動のフォルダ作成ツールを自分で作る

2026-12-14 時点

## このガイドの使い方

このガイドは、Windows 向けのフォルダ作成ツールを自分の手で作り、GitHub Actions で自動テストするまでの道しるべです。完成版は [ConniConni/work-automation-tools](https://github.com/ConniConni/work-automation-tools) にありますが、写さずに作り、詰まったときだけ該当箇所を見てください。

**対象**: Python の基本文法（変数、if、for、関数、リスト、辞書）が分かるジュニアエンジニア。

**ゴール（完成の定義）**

- 設定ファイル（JSON）を書き換えるだけで、作るフォルダ構成を変えられる
- トップフォルダは実行のたびに指定できる
- `.bat` のダブルクリックで、Windows 上で動く
- pytest の自動テストがあり、GitHub Actions の Windows 環境で通る
- 公開リポジトリに、個人情報や社内情報を出さずに置けている

**進め方のルール**

1. 各フェーズの「考える問い」に、まず自分の答えをメモする
2. 「完了条件」を満たしたら次のフェーズへ進む
3. 15 分手が止まったら、このガイドの「詰まったときの逆引き表」を見る
4. それでも進まなければ、完成版の `make-dirs/CODE_GUIDE.md` と該当ファイルを見る
5. 答えを見たら一度閉じて、自分の言葉とコードで書き直す（写すと身につかない）

## 全体マップ

作業は 8 つのフェーズに分かれます。前のフェーズの完了条件を満たしてから次へ進むと、手戻りが少なくなります。

| # | フェーズ | やること | 完了条件 |
| --- | --- | --- | --- |
| 1 | 要件整理 | 「毎回変わるもの」「ときどき変わるもの」「変わらないもの」を分ける | 要件を箇条書き 1 枚で説明できる |
| 2 | 技術選定 | 言語と起動方法を決める | 選んだ理由を 3 行で説明できる |
| 3 | 設定ファイル設計 | config.json の形を決める | パターン 1・2 を JSON で書ける |
| 4 | 実装 | 関数に分けて少しずつ作る | 手元で本当にフォルダができる |
| 5 | Windows 対応 | 文字コード・使えない名前・起動方法に対応する | .bat から起動でき、日本語のフォルダ名が正しくできる |
| 6 | テスト | pytest で動作を自動確認する | `python -m pytest` が全部通る |
| 7 | Git 管理と公開準備 | コミットし、公開してよい状態か点検する | 公開前チェックリストが全部 OK |
| 8 | GitHub Actions | Windows 上でテストを自動実行する | Actions の結果が緑（成功） |

フェーズ 4〜6 は行き来して構いません。関数を 1 つ作るたびにテストを 1 つ書くのが理想です。

## 必要な知識チェックリスト

全部を先に勉強する必要はありません。各フェーズで必要になった時点で、この表の「自分に問う」に答えられるか確かめ、答えられなければ右端のキーワードで調べてください。

| 分野 | 最低限必要なこと | 自分に問う | 調べるキーワード | 使うフェーズ |
| --- | --- | --- | --- | --- |
| Python 基本 | 関数、リスト、辞書、for、if、f-string | 関数に値を渡し、結果を return で返せるか | Python 関数 return、f-string | 4 |
| ファイルとパス | pathlib でパスをつなぐ、存在確認、フォルダ作成 | `Path("a") / "b"` が何になるか説明できるか | pathlib mkdir parents、Path.exists | 4 |
| JSON | JSON の書き方と、Python の辞書・リストとの対応 | `[ ]` と `{ }` がそれぞれ Python の何になるか | json.loads、JSON 末尾カンマ | 3, 4 |
| 例外処理 | try / except、自作の例外クラス、raise | エラーを「投げる側」と「受け取る側」を分けて説明できるか | Python 例外 自作クラス、raise from | 4 |
| コマンドライン引数 | argparse で位置引数とオプションを受け取る | `-y` を付けたら確認を飛ばす処理を書けるか | argparse store_true、nargs='?' | 4 |
| 文字コード | UTF-8、BOM、cp932（Shift-JIS）、改行コード CRLF / LF | BOM とは何か、なぜ Windows で問題になるか | UTF-8 BOM メモ帳、utf-8-sig、CRLF LF | 5 |
| Windows のファイル名 | 使えない文字、予約名、末尾の空白・ピリオド | `CON` というフォルダが作れない理由 | Windows ファイル名 予約語 | 5 |
| バッチファイル | `%~dp0`、`%*`、`pause`、`errorlevel` | .bat と同じ場所の .py を呼ぶ方法 | バッチ %~dp0、%* 引数 | 5 |
| pytest | テスト関数、assert、tmp_path、monkeypatch、parametrize | 実際のフォルダを汚さずにテストする方法 | pytest tmp_path、pytest monkeypatch input | 6 |
| Git | init、add、commit、log、.gitignore、.gitattributes | 「コミット」と「プッシュ」の違い | git 基本操作、gitattributes eol | 7 |
| GitHub と公開 | リポジトリ作成、公開と非公開の違い、noreply メール | 公開リポジトリで誰に何が見えるか | GitHub noreply メール、gh repo create | 7 |
| GitHub Actions | ワークフロー YAML、runs-on、steps、shell | `pwsh` と `powershell` の違い | GitHub Actions windows-latest、setup-python | 8 |

## フェーズ1〜3：作る前に考えること

コードを書く前に「何を変えられるようにするか」を決めると、後の設計がほぼ自動で決まります。

### フェーズ1：要件整理

**考える問い**

- 実行のたびに変わるものは何か（例：トップフォルダ）
- ときどき変わるものは何か（例：フォルダ構成のパターン）
- ほとんど変わらないものは何か（例：「フォルダを作る」という処理そのもの）
- 同じフォルダがすでにあったら、どうするか（上書き？ スキップ？ エラー？）
- 設定や入力を間違えたら、どうなってほしいか
- 誰が、どんな PC で使うか

**判断基準**: 毎回変わるもの → 実行時に入力。ときどき変わるもの → 設定ファイル。変わらないもの → コード。

**注意**: 「既存のフォルダの中身を消さない」は必ず要件に入れてください。自動化ツールの事故で一番多いのは、意図しない上書きと削除です。

### フェーズ2：技術選定

**考える問い**: 使う PC に追加で何かを入れる必要はあるか。文字化けの危険はないか。会社のルールで禁止されていないか。

| 選択肢 | 良い点 | 注意点 |
| --- | --- | --- |
| PowerShell | Windows に最初から入っている | 日本語を含む .ps1 は BOM 付き UTF-8 で保存しないと文字化けする。実行ポリシーで止められることがある |
| Python + .bat | 文字コードの扱いが素直。標準機能だけで作れる。学習に向く | 使う PC に Python が必要 |
| Python を .exe 化 | Python がない PC でも動く | ウイルス対策ソフトに誤検知されやすい |

完成版は「使う PC に Python 3.11 が入っている」ので Python + .bat を選びました。自分の環境で同じ条件か、先に確認してください。

### フェーズ3：設定ファイル設計

**考える問い**

- 利用者はメモ帳で編集する。どんな書き間違いをしそうか
- パターンを増やすとき、どこをコピーすれば済むか
- 1 つのフォルダだけ下位フォルダを変えたいとき、どう書くか

**判断基準**: 最初は一番単純な形にする。必要になってから広げる。JSON は Python の標準機能（json）で読めて、Windows でも編集しやすいので向いています。

**設計の骨組み（この形から考え始める）**

```json
{
  "patterns": [
    {
      "name": "パターン2",
      "subfolders": ["成果物"],
      "folders": ["030.Research", "040.Design"]
    }
  ]
}
```

**完了条件**: パターン 1 とパターン 2 を、この形で書き切れる。

**注意**: 公開するリポジトリに置く設定には、社内の工程名・案件名・パスを書かないでください。サンプル用の一般的な名前にします。

## フェーズ4〜5：実装とWindows対応

一度に全部を書かず、「動く最小のもの」を作ってから 1 機能ずつ足してください。各ステップの終わりに必ず実行して確かめます。

### フェーズ4：実装の順序

1. config.json を読んで、中身を print するだけのスクリプトを作る
2. 「作るフォルダのパスのリスト」を返す関数を作る。この段階ではフォルダを作らず、リストを print して確認する
3. フォルダ名のチェック関数を作る（使えない文字、予約名、末尾の空白・ピリオド）
4. 作成予定のツリーを表示し、`y` を入力したらリストのフォルダを作る
5. トップフォルダとパターンを、コマンドライン引数または対話入力で受け取る
6. 利用者のミスを専用の例外クラスで投げ、1 か所でまとめて表示する

**関数の形のヒント**（中身は自分で書く）

```python
def load_config(path: Path) -> Config: ...          # 読む + 検証する
def check_folder_name(name: str) -> str | None: ...  # 問題があれば理由を返す
def build_targets(root: Path, pattern) -> list[Path]: ...  # フォルダは作らない
def create_dirs(targets: list[Path]) -> tuple[int, int]: ...  # ここだけが作る
def main(argv: list[str] | None = None) -> int: ...  # テストから呼べる形
```

**大事な考え方**

- **計算と副作用を分ける**: 「何を作るか」を計算する関数と、「実際に作る」関数を分ける。確認画面とテストが簡単になる
- **入口で検証する**: 設定ファイルを読んだ直後に型を確かめる。`"subfolders": "成果物"` と `[ ]` を忘れると、Python は 1 文字ずつ回して「成」「果」「物」の 3 フォルダを作ってしまう
- **エラーは投げる側と表示する側を分ける**: 各関数は問題を見つけたら raise するだけにし、main で受け取って表示する
- **何度実行しても安全にする**: すでにあるフォルダはスキップし、中のファイルを消さない

**完了条件**: 自分の PC の作業用フォルダで、パターン 1・2 の両方が正しく作られる。2 回実行しても中身が消えない。

### フェーズ5：Windows特有の落とし穴

Mac や Linux で書いて Windows で使う場合、ここで一番つまずきます。

| 問題 | 起きること | 対策 |
| --- | --- | --- |
| 使えない文字 `< > : " / \ \| ? *` | フォルダが作れずエラー | 作る前にチェックして分かりやすいメッセージを出す |
| 予約名 `CON` `NUL` `COM1` など | 作れない、または変な動きをする | 大文字・小文字を区別せずにチェックする |
| 末尾の空白・ピリオド | Windows が黙って削り、設定と違う名前になる | エラーにする |
| メモ帳で保存した BOM 付き UTF-8 | json の読み込みで失敗する | `encoding="utf-8-sig"` で読む |
| 出力をファイルやパイプに流す | cp932 などで表せない文字があると落ちる | `sys.stdout.reconfigure(errors="replace")` |
| .bat の改行が LF | cmd.exe が誤動作することがある | .bat は CRLF・ASCII で保存し、`.gitattributes` に `*.bat text eol=crlf` |
| `py` と `python` | PC によって片方しか使えない | .bat で `py` を先に試し、なければ `python` |
| ドラッグ＆ドロップしたパス | 前後に `"` が付く | 前後の `"` と空白を取り除く |
| .bat が一瞬で閉じる | エラーが読めない | 最後に `pause` を入れる |
| 共有フォルダ上の .bat | 挙動が変わることがある | ローカルにコピーしてから実行して確認する |

**Mac で開発している場合の確認手段**: Apple Silicon の Mac では Docker で Windows を動かせません。GitHub Actions の Windows 環境（フェーズ8）か、UTM で Windows 11 の仮想マシンを作って確認します。

**完了条件**: Windows 上で .bat をダブルクリックし、日本語名のフォルダ（例：成果物）が正しく作られる。

## フェーズ6：テスト

テストは「要件を、実行できる形で書いたもの」です。フェーズ1で書いた要件 1 行につき、テストを 1 つ以上作るのが目安です。

**考える問い**

- 要件のうち、壊れたら一番困るものはどれか（例：既存のファイルが消えない）
- 正しい入力だけでなく、間違った入力でどうなるべきか
- 本物のフォルダや本番の設定を汚さずに確かめるには、どうするか

**最低限そろえたいテスト**

- [ ] パターン 1・2 で、期待どおりのフォルダが全部できる
- [ ] 2 回実行しても、中のファイルが消えない
- [ ] 使えないフォルダ名が設定にあると、エラーになる
- [ ] 壊れた JSON や `[ ]` の付け忘れが、分かりやすいエラーになる
- [ ] 同名のファイルがあるとき、エラーで止まる
- [ ] 確認で `n` を選ぶと、何も作られない
- [ ] （Windows のみ）.bat から起動できる

**pytest でよく使う機能**

| 機能 | 使いどころ |
| --- | --- |
| `tmp_path` | テストごとの使い捨てフォルダ。ここにフォルダを作れば後片付け不要 |
| `capsys` | print の出力を捕まえて中身を確かめる |
| `monkeypatch` | `input()` を差し替えて、キーボード入力を自動化する |
| `@pytest.mark.parametrize` | 同じテストを入力だけ変えて何回も回す |
| `@pytest.mark.skipif` | Windows 以外では .bat のテストを飛ばす |
| `pytest.raises` | エラーが起きることを確かめる |

**注意**

- **テスト用の設定ファイルを分ける**: 本番の config.json を使うと、利用者が編集した瞬間にテストが落ちます。`tests/fixtures/config.json` のような固定の設定を用意します
- **main を引数で呼べるようにする**: `main(["D:\\x", "-p", "2", "-y"])` の形にしておくと、コマンドを起動せずにテストできます
- **先に失敗するテストを書く**: テストが本当に失敗を検出できるか確かめてから、実装を直します
- **`ModuleNotFoundError` が出たら**: `pytest.ini` に `pythonpath = .` を書くと、テストから本体を import できます

**完了条件**: `python -m pytest -v` で全部のテストが通る。わざとコードを壊すと、どれかのテストが落ちる。

## フェーズ7〜8：Git管理、公開、GitHub Actions

公開リポジトリに一度 push したものは、消しても誰かにコピーされている可能性があります。**最初の push の前に必ず点検する**のが、このフェーズで一番大事なことです。

### フェーズ7：Git管理と公開前の点検

**最初に用意するファイル**

- `.gitignore`: `__pycache__/` `.pytest_cache/` `.venv/` `.DS_Store` などを入れて、自動生成されるファイルをコミットしない
- `.gitattributes`: `*.bat text eol=crlf` で、.bat の改行を CRLF に固定する

**コミットの習慣**

- 動く単位で小さくコミットする（1 コミット = 1 つの変更）
- メッセージは `feat:` `fix:` `docs:` `chore:` などで始める（Conventional Commits）

**公開前チェックリスト**（全部に印が付くまで push しない）

- [ ] コミットの作成者メールが noreply アドレスになっている（`git log --format='%an <%ae>'` で確認）
- [ ] このリポジトリだけ noreply を使う設定にした（`git config user.email "<ID>+<ユーザー名>@users.noreply.github.com"`）
- [ ] GitHub の Settings → Emails で「Keep my email addresses private」をオンにした
- [ ] 会社名・案件名・社内の工程名・社内パス・サーバー名が、今のファイルにない
- [ ] 同じものが**過去のコミット**にもない（`git log -p | grep 調べたい語` で確認）
- [ ] パスワード・トークン・API キーが入っていない
- [ ] push するブランチを指定している（`git push origin main`）。`git push --all` は使わない

**過去のコミットに問題があったら**: まだ一度も push していなければ、履歴を作り直してから push できます（完成版では、すべての変更を 1 つのコミットにまとめ直しました）。push した後の書き換えは難しく、手遅れのこともあります。迷ったら手を止めて、先輩に相談してください。

### フェーズ8：GitHub Actions

**考える問い**: 本番の PC と同じ条件はどこまで再現できるか。何が再現できないか。

ワークフローは `.github/workflows/<ツール名>.yml` に置きます。押さえる設定は次のとおりです。

| 設定 | 意味 | ポイント |
| --- | --- | --- |
| `on: push` + `paths:` | 指定したフォルダが変わったときだけ動かす | ツールが増えても無駄に動かない |
| `workflow_dispatch:` | GitHub の画面から手動で実行できる | 既定ブランチ（main）にあるときだけ使える |
| `runs-on: windows-latest` | Windows のマシンで動かす | 中身は Windows Server 2025（英語環境） |
| `actions/setup-python` + `python-version: "3.11"` | 本番と同じ Python にそろえる | マシンには他のバージョンも入っている |
| `defaults.run.working-directory` | コマンドを実行するフォルダ | ツールのフォルダを指定する |
| `shell: powershell` / `pwsh` | Windows PowerShell 5.1 / PowerShell 7 | 何も書かないと `pwsh`（7）になる。5.1 で確かめたいときは `powershell` を明示する |

**再現できないこと**: ダブルクリックや手入力の操作感、日本語 Windows の文字コード環境。`py` は入っている中で一番新しい Python を選ぶので、.bat 経由のテストは 3.11 以外で動くことがあります（ログの `py -0p` で確認できます）。

**料金**: 公開リポジトリは無料です。非公開リポジトリは GitHub Free で毎月 12 ドル分まで無料で、Windows は 1 分 0.010 ドルです（2026 年 12 月時点）。

**完了条件**: push すると Actions が動き、結果が緑になる。わざとテストを壊して push すると赤になる。

## 詰まったときの逆引き表

エラーが出たら、まず**エラーメッセージの最後の行**を読み、下の表の「症状」で探してください。表にないものは、最後の行をそのまま検索します。

| 症状 | よくある原因 | 対処 |
| --- | --- | --- |
| `json.decoder.JSONDecodeError` | 最後の要素の後ろに `,` がある。`\` が 1 つだけ。`"` の閉じ忘れ | エラーの行番号と文字位置を見る。パスの `\` は `\\` と 2 つ重ねる |
| `UnicodeDecodeError`（設定を読むとき） | `encoding` を指定せずに開き、Windows の既定（cp932）で読んだ | `encoding="utf-8-sig"` を指定する |
| `UnicodeEncodeError`（表示するとき） | 出力をファイルやパイプに流し、cp932 などで表せない文字があった | `sys.stdout.reconfigure(errors="replace")` |
| 「成」「果」「物」の 3 フォルダができた | `"subfolders": "成果物"` と `[ ]` を付け忘れた | 読み込み直後に「リストか」をチェックする |
| フォルダ名が設定と少し違う | 末尾の空白やピリオドを Windows が削った | 名前チェックでエラーにする |
| `FileExistsError` / `NotADirectoryError` | 同じ名前の**ファイル**がある | 作る前に確認し、分かりやすいエラーにする |
| .bat をダブルクリックすると一瞬で閉じる | エラーで終了し、画面が閉じた | 最後に `pause` を入れる。コマンドプロンプトから実行してエラーを読む |
| `'py' は、内部コマンドまたは外部コマンド…として認識されていません` | Python ランチャーが入っていない | python.org のインストーラーで入れる。または `python` で起動する |
| .bat の中で日本語が化ける、行が変な所で切れる | .bat が UTF-8 や LF 改行で保存されている | .bat は ASCII（英数字）だけで書き、CRLF で保存する |
| .ps1 で日本語が化ける、構文エラーになる | Windows PowerShell 5.1 が BOM なし UTF-8 を Shift-JIS として読んだ | BOM 付き UTF-8 で保存する |
| `このシステムではスクリプトの実行が無効になっている` | PowerShell の実行ポリシー | `powershell -ExecutionPolicy Bypass -File ...` で起動する。会社の制限なら管理者に相談 |
| pytest で `ModuleNotFoundError: No module named 'make_dirs'` | テストから本体のフォルダが見えていない | `pytest.ini` に `pythonpath = .` を書き、ツールのフォルダで実行する |
| config.json を編集したらテストが落ちた | テストが本番の設定を使っている | テスト専用の設定ファイルを用意する |
| 手元では通るのに Actions（Windows）で落ちる | パス区切り、文字コード、改行、Python のバージョンの違い | ログの最初の失敗を読む。`py -0p` で使われた Python を確認する |
| Actions が動かない | `.github/workflows/` の場所違い、`paths:` に当てはまらない | 置き場所と `paths:` を確認する。手動実行ボタンは main にあるときだけ出る |
| `git push` が `GH007` で拒否された | メール非公開設定なのに、個人メールのコミットを push した | コミットの作成者を noreply アドレスにする |
| `gh` で `authentication` エラー | ログインが切れている | `gh auth login` を実行する |
| Mac の Docker で Windows が起動しない | Apple Silicon では Windows のコンテナが動かない | GitHub Actions か UTM を使う |
| 公開した後に、社内情報や個人メールに気付いた | 公開前の点検漏れ | すぐ非公開にして、先輩か管理者に相談する。自己判断で強制 push しない |

## 質問のしかたと参考リンク

30 分調べても進まないときは、人か AI に質問してください。良い質問は、それだけで半分解決します。

**質問テンプレート**

1. やりたいこと（例：config.json を読んでパターン一覧を表示したい）
2. やったこと（実行したコマンドと、関係するコードの数行）
3. 期待した結果
4. 実際の結果（エラーメッセージは省略せず全文）
5. 環境（OS、Python のバージョン、どこで実行したか）
6. すでに試したこと

**注意**: AI や外部のサイトに質問するときは、社内の名前・パス・設定の中身を貼らないでください。サンプルの名前に置き換えてから貼ります。

**参考リンク**

| 分野 | リンク |
| --- | --- |
| 完成版のコード | [work-automation-tools](https://github.com/ConniConni/work-automation-tools)（`make-dirs/CODE_GUIDE.md` にコードの読み方） |
| Python 標準ライブラリ | [pathlib](https://docs.python.org/ja/3/library/pathlib.html) · [json](https://docs.python.org/ja/3/library/json.html) · [argparse](https://docs.python.org/ja/3/library/argparse.html) |
| pytest | [pytest ドキュメント](https://docs.pytest.org/) |
| Windows のファイル名のルール | [Naming Files, Paths, and Namespaces](https://learn.microsoft.com/ja-jp/windows/win32/fileio/naming-a-file) |
| コミットメッセージ | [Conventional Commits](https://www.conventionalcommits.org/ja/v1.0.0/) |
| GitHub Actions の書き方 | [Workflow syntax](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax) |
| Actions で使える Windows 環境 | [actions/runner-images](https://github.com/actions/runner-images) |
| Actions の料金 | [GitHub Actions billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions) |
| Mac で Windows を動かす | [UTM: Windows 11 ガイド](https://docs.getutm.app/guides/windows/) · [Windows 11 Arm64 ISO](https://www.microsoft.com/en-us/software-download/windows11arm64) |
