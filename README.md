# dotfiles

この Linux マシンで実際に使っている設定を chezmoi で保存するリポジトリ。
管理場所は chezmoi 標準の `~/.local/share/chezmoi` に統一する。

## ターミナル環境をまとめてセットアップ

対象は **Ubuntu 22.04 / x86_64**。通常のユーザーで次を実行する。
apt とログインシェルの変更に必要な箇所だけ sudo を使用する。

```sh
bash ~/.local/share/chezmoi/bootstrap.sh
```

新しいPCでは、この版を含むリポジトリを取得してから実行する。
この版が GitHub に push されるまでは、現在のローカルコピーを使う。

```sh
git clone https://github.com/SomeKindOfDuck/dotfiles.git ~/.local/share/chezmoi
bash ~/.local/share/chezmoi/bootstrap.sh
```

`bootstrap.sh` 単体をコピーして実行する方法でも、標準の場所にリポジトリが
なければ clone する。既存のリポジトリを自動で pull することはない。

```sh
bash ~/.local/share/chezmoi/bootstrap.sh --dry-run    # 変更予定のみ。通信・書き込みなし
bash ~/.local/share/chezmoi/bootstrap.sh --check      # 現状と定義を照合。不足・差分は終了コード1
bash ~/.local/share/chezmoi/bootstrap.sh --with-ai    # Codex / Claude Code も導入
bash ~/.local/share/chezmoi/bootstrap.sh --no-desktop # SSH先など。Alacritty・フォント・GNOMEを省略
```

ログインシェルを変更したくない場合は `--no-chsh` を追加する。
途中で失敗したら原因を解消して同じコマンドを再実行できる。
初回は Rust 製CLIとRパッケージのビルドに時間がかかる。
デスクトップのキー設定と既定シェルを使うには、完了後にログインし直す。
GNOME セッションがない場合、キー設定は保留されるのでデスクトップ上で再実行する。

| 復元するもの | 内容 |
| --- | --- |
| シェル | fish、Starship、direnv、fzf、既存のエイリアス・`.venv` 自動有効化 |
| ターミナル | tmux のキー設定、Alacritty 0.12.1、現在有効な YAML、Hack Nerd Font 3.0.2 |
| CLI | exa、bat、fd、ripgrep、bottom、Git、jq |
| Neovim | 0.12.6、設定・キー設定、`lazy-lock.json` のプラグイン、CoC拡張8個、Tree-sitterパーサー |
| 言語環境 | Node 24.13.0 / npm、uv / Python、IPython、pynvim、isort、R / radian、R・Lua・C/C++言語サーバー |
| GNOME | Alt+ReturnでAlacritty、Alt+BackSpaceで閉じる、CapsをCtrl、Mozc＋日本語配列 |
| 任意 | `--with-ai` で Codex 0.172.0、Claude Code 2.1.316。認証は各PCで行う |

バージョン・配布URL・SHA256は [setup/terminal.json](setup/terminal.json)、
CoC拡張とその依存関係は [setup/coc/package-lock.json](setup/coc/package-lock.json) に保存。
Rust製CLIは現在と同じ Rust 1.70.0 と各crateのロックファイルでビルドする。
Nodeは公式配布物をユーザー領域に置く。新たなNode管理ツールやYarnは必要ない。

これは現在の操作環境を復元するための構成。aptの更新版、R言語サーバーの間接依存、
IPythonの互換8系、AIツールの自動更新まで固定したOSイメージではない。
Alacrittyやexaを含む古いバージョンの更新は、別途動作確認して定義を更新する。
GNOMEは選択したキー・入力設定だけを扱い、テーマ・拡張機能・ディスプレイ設定は対象外。

Julia、Poetry、pyenv、Anaconda、Zotero、ImageJ、自作・研究用CLIは導入しない。
既存の研究プロジェクト、`.venv`、旧pyenv/conda環境も変更・削除しない。
認証情報、SSH鍵、履歴、AIのローカル状態は復元対象外。

## セットアップのバックアップ

設定の反映前に、管理対象の既存ファイルを
`~/.local/state/dotfiles/bootstrap/<日時>/files/` に元の相対パスで保存する。
`new-files.json` は今回初めて作成する設定、`gnome.json` は変更前のGNOME設定、
`login-shell.txt` は変更前のログインシェル。必要な項目だけ作成される。
一度実行するたびに別のバックアップを作る。

設定を戻す場合は対象のバックアップを選び、`files/` 内の必要なファイルをホームの
同じ場所へ戻す。新規作成ファイルは `new-files.json` を確認して必要なものだけ削除する。
GNOMEの記録には schema・path・key・元のGVariant値を保存している。
aptやツールの導入を含む全操作の自動ロールバックではない。

## ファイルの関係

```text
~/.config/nvim など、アプリが読む実ファイル
    ── chezmoi add / re-add ──> このリポジトリ
    <──── chezmoi apply ────── このリポジトリ

このリポジトリ ── git commit ──> ローカル履歴 ── git push ──> GitHub
```

chezmoi は常時同期しない。実ファイルを編集しただけではリポジトリに保存されず、
`git commit` しただけでは GitHub に送信されない。

`private_dot_config/nvim/init.lua` は `~/.config/nvim/init.lua` に対応する。
`dot_` は先頭の `.`、`private_` はファイル・ディレクトリの権限を表す。
`private_` は暗号化でも GitHub の非公開設定でもない。

## 普段の保存手順

いつもの `~/.config/...` を編集したら、既に管理しているファイルを取り込む。

```sh
chezmoi re-add
chezmoi git -- diff
chezmoi git -- add -A
chezmoi git -- commit -m "Update Linux dotfiles"
```

新しく作ったファイルは明示して追加する。`re-add` は新規ファイルを発見しない。

```sh
chezmoi add ~/.config/nvim/lua/plugins/example.lua
```

実ファイルを削除したときは、管理元からも外す。`forget` 自体は実ファイルを削除しない。

```sh
chezmoi forget ~/.config/nvim/lua/plugins/example.lua
```

どちらの場合も、続けて上の `diff` / `add` / `commit` で保存する。
GitHub へ公開・同期する際は、変更内容を確認してから明示的に push する。
自動 commit / push は無効。

## 確認と反映

```sh
chezmoi source-path        # ~/.local/share/chezmoi
chezmoi cd                 # 管理リポジトリでシェルを開く
chezmoi managed            # 管理対象
chezmoi status             # 実ファイルとの差分概要
chezmoi diff               # apply で実ファイルに加わる変更
chezmoi git -- status      # リポジトリの未コミット変更
```

`chezmoi diff` と `git diff` は方向が異なる。
現在の実ファイルを保存する操作は `add` / `re-add`。
リポジトリ側の変更を実ファイルに反映するときだけ、`chezmoi diff` を確認して
`chezmoi apply` を実行する。`chezmoi update` は取得に加えて反映も行う。

## 管理対象

| 設定 | 対象 |
| --- | --- |
| シェル | `.bashrc`、`.bash_logout`、`.profile`、fish の `config.fish`、配色・キー設定 |
| Neovim | `init.lua`、`lua/`、`coc-settings.json`、`lazy-lock.json` |
| ターミナル | Alacritty の TOML / 既存 YAML、`.tmux.conf` |
| Git | `.gitconfig`、`.config/git/ignore` |
| Python | uv の設定、プロジェクト環境を使う `ipython` ランチャー |
| その他 | bottom の `bottom.toml` |

認証情報、履歴、キャッシュ、AI ツールの実行状態やローカル許可は対象外。
fish の `fish_variables` は自動更新される状態ファイルなので Git 管理しない。
ユーザーサービスは対象外。GNOMEの選択した設定はセットアップスクリプトが反映する。
Alacritty 0.12.1 は YAML を読むため、現在有効な設定をそのまま復元する。
保存済みの小さな TOML は残しているが、0.12.1で有効な設定とは扱わない。

## Python のセットアップ

Python 本体と Python 製の共通ツールは uv で管理する。fish は pyenv / conda を
初期化しない。`bootstrap.sh` は以下のPython部分も自動で実行する。
Python部分だけを再実行する場合は uv とシステムRが入った状態で次を使う。

```sh
chezmoi apply
bash ~/.local/share/chezmoi/scripts/setup-python.sh
```

このスクリプトは標準 Python 3.11.15、radian 0.6.6、Pygments 2.15.1、
pynvim 0.6.0、Neovim の import 整理用 isort 5.13.2 を用意する。
移行時の挙動を保つため、radian と Pygments は
Python 3.10.12、pynvim は Python 3.12.7 の独立した uv tool 環境で動かす。
標準 Python は以前の pyenv の 3.11.12 から、既存の uv 管理版 3.11.15 に変わる。
これはシェルの `python` / `python3` の既定値。uv 全体のバージョン固定は設けず、
プロジェクトの `.python-version` / `.venv` を優先する。
既存の同名コマンドを強制上書きするオプションは付けていない。

`ipython` は現在の `.venv` に IPython 8 系を重ねて起動する。プロジェクトの
依存関係・ロックファイルを同期せず、IPython は uv のキャッシュに分離する。
Python バージョンごとに互換性のある 8 系を解決するため、IPython の依存関係は
完全なバージョン固定ではない。Neovim の既存の `ipython` 呼び出しもこれを使う。

新規プロジェクトでは `uv python pin 3.12`、`uv venv --managed-python`、
`uv add ...`、`uv run ...` を使う。pyenv のように `.python-version` だけで
シェルの `python` が自動で切り替わることはない。fish の既存の `.venv`
自動有効化は維持している。

既存の研究用 `.venv` や conda 環境は、このセットアップでは変更・削除しない。
古い `.venv` は pyenv 配下の Python を参照しているため、その移行が済むまで
`~/.pyenv` を削除しない。旧環境用の実ファイル `.condarc` はこのPCに残し、
今後の dotfiles 管理・新規セットアップからは外している。
現在の移行範囲と残存依存は [Python 移行記録](docs/python-uv-migration.md) を参照。

## このマシンの chezmoi 設定

管理リポジトリの実体は `~/.local/share/chezmoi` に置く。
`~/.config/chezmoi/chezmoi.toml` では `sourceDir` を指定せず、標準の場所を使う。
`~/Programs/Github/dotfiles` に別コピーやシンボリックリンクは置かない。
このマシン固有の chezmoi 設定と変更前のバックアップは Git 管理の外に置く。
`umask = 0o022` を指定し、設定ファイルは `644`、通常の設定ディレクトリは `755`、
`private_` のディレクトリは `700` とする。

## 検証（2026-12-02）

- Ubuntu 22.04上で公式バイナリ4種を展開し、起動・バージョンを確認。
- Rust製CLI7個を別のインストール先へ新規ビルドし、すべて成功。
- 空のNeovim設定・データ領域からプラグイン23個を復元。コミットとロックファイルが一致し、CoC起動・テーマ・パーサーを確認。
- CoC拡張8個を `npm ci` で復元。Lua言語サーバーの新規配置も確認。
- 既存のRユーザー・サイトライブラリを使わず、R言語サーバーのビルド・ロードを確認。
- 隔離したホームでPython本体・uv tools・IPython・Codex・Claude Codeを新規導入。
- バックアップ、チェックサム不一致、危険なアーカイブ、dry-run、GNOME既存ショートカット保持の自動テストを実施。

新規OS全体への通し実行、実際のログインシェル変更、GNOMEのキー操作そのものは
この検証では行っていない。GNOMEの変更処理はメモリ上のGSettingsで検証した。
このPCで `--check --with-ai` を実行した際の不足は `clangd`。新規セットアップではaptから導入する。

```sh
GSETTINGS_BACKEND=memory /usr/bin/python3 -m unittest discover -s tests -v
bash bootstrap.sh --dry-run
bash bootstrap.sh --check
```

復旧の記録・バックアップの場所は [復旧記録](docs/linux-recovery-2026-11-09.md) にある。

公式リファレンス: [日常操作](https://www.chezmoi.io/user-guide/daily-operations/)、
[add](https://www.chezmoi.io/reference/commands/add/)、
[re-add](https://www.chezmoi.io/reference/commands/re-add/)、
[forget](https://www.chezmoi.io/reference/commands/forget/)。
