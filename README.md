# dotfiles

この Linux マシンで実際に使っている設定を chezmoi で保存するリポジトリ。
管理場所は chezmoi 標準の `~/.local/share/chezmoi` に統一する。

## 新しいPCへのセットアップ

Ubuntuをインストールした後、以下を順番に行う。
対象は **Ubuntu 22.04 / 26.04、x86_64**。デスクトップのキー設定はGNOME向け。
インターネット接続と、sudoを使える通常のログインユーザーが必要。
設定先は標準の `~/.config` と `~/.local/share` を使う。

### 1. OSを確認して、取得用のツールを入れる

端末を開き、OSとCPUアーキテクチャを確認する。
`VERSION_ID="22.04"` または `"26.04"`、`ID=ubuntu`、`x86_64` が対象。

```sh
cat /etc/os-release
uname -m
```

リポジトリの取得とセットアップの起動に必要なものを用意する。
chezmoi、fish、Node、uvなどは後のスクリプトが導入する。

```sh
sudo apt-get update
sudo apt-get install -y git ca-certificates python3
```

### 2. dotfilesを取得する

移行元PCで使いたい変更をcommit・pushしてから、新しいPCで取得する。
移行元にだけある未pushのコミットや未コミットの変更は、cloneでは取得できない。
公開リポジトリのHTTPS cloneには、GitHubのSSH鍵は不要。

```sh
git clone https://github.com/SomeKindOfDuck/dotfiles.git ~/.local/share/chezmoi
ls ~/.local/share/chezmoi/bootstrap.sh ~/.local/share/chezmoi/scripts/bootstrap.py
```

最後のコマンドで、`bootstrap.sh` と `scripts/bootstrap.py` の両方が表示されることを確認する。
`~/Programs/Github/dotfiles` にもう一つのコピーを作る必要はない。

すでに `~/.local/share/chezmoi` がある場合は、cloneを繰り返さず、まず状態を確認する。

```sh
git -C ~/.local/share/chezmoi status --short --branch
```

ローカルの変更がなく、GitHubの版を取り込む場合は次を実行する。
`--ff-only` で更新できない場合は、ローカルとGitHubの履歴を確認してから進める。

```sh
git -C ~/.local/share/chezmoi pull --ff-only
```

### 3. 導入内容とオプションを確認する

まず変更予定を見る。このコマンドは通信も書き込みも行わない。

```sh
bash ~/.local/share/chezmoi/bootstrap.sh --dry-run
```

| オプション | 用途 |
| --- | --- |
| 指定なし | デスクトップ向け。ターミナル一式・GNOMEキー設定を導入し、ログインシェルをfishにする |
| `--with-ai` | CodexとClaude Codeも導入する。ログインは後で行う |
| `--no-desktop` | SSH先などで、Alacritty・フォント・GNOME・日本語入力の導入を省略する |
| `--no-chsh` | 現在のログインシェルを維持する |
| `--user-only` | 既存PCでaptとログインシェル変更を省略する。ビルド用ライブラリは事前に必要 |

オプションは組み合わせられる。例えば、SSH先の確認なら
`--dry-run --no-desktop --no-chsh` を指定する。
`--no-desktop` だけでは、ログインシェルのfishへの変更は省略されない。

### 4. セットアップを実行する

デスクトップPCでは、GNOMEにログインした状態の端末で実行する。
スクリプト全体にsudoを付けず、通常のユーザーで起動する。
aptとログインシェルの変更に必要な箇所だけsudoのパスワード入力を求められる。

```sh
bash ~/.local/share/chezmoi/bootstrap.sh
```

AI CLIも使う場合は、上のコマンドの代わりに次を実行する。

```sh
bash ~/.local/share/chezmoi/bootstrap.sh --with-ai
```

SSH先でデスクトップ環境を入れず、現在のログインシェルも維持する場合は次を使う。

```sh
bash ~/.local/share/chezmoi/bootstrap.sh --no-desktop --no-chsh
```

初回はGit・tmux・Tree-sitter CLI・Alacritty・Rパッケージをビルドするため、処理完了まで待つ。
GitのビルドにもCargoを使うため、スクリプトが先にRust／Cargoを導入する。
設定の反映前にはバックアップを作成し、保存先を `Backup:` として表示する。
既存の管理対象設定はリポジトリの内容に置き換わるので、すでに設定のあるPCでは
先に変更予定と[バックアップの説明](#セットアップのバックアップ)を確認する。
chezmoiの設定反映・Pythonセットアップ・Neovimのプラグイン導入はスクリプトに含まれ、
別途実行する必要はない。

### 5. ログインし直して確認する

デスクトップではログアウトしてログインし直す。SSH先では接続し直す。
続いて、導入時と同じオプションを付けてチェックする。
標準構成なら次を実行する。

```sh
bash ~/.local/share/chezmoi/bootstrap.sh --check
```

AI CLIを含めた場合は `--check --with-ai`、SSH先の例なら
`--check --no-desktop --no-chsh` にする。

| 表示 | 意味・次の操作 |
| --- | --- |
| `OK` | その項目は導入定義と一致している |
| `CHECK` | コマンドの不足、バージョン違い、設定の差分などがある。項目を確認する。終了コードは1 |
| `SKIP GNOME settings` | GNOMEセッションがなく、キー設定は未確認。デスクトップの端末で標準構成のセットアップを再実行する |

デスクトップでは、実際の操作も確認する。

- **Alt+Return**でAlacrittyが開き、fishのプロンプトとフォントが表示される。
- **Caps**がCtrlとして働き、**Alt+BackSpace**でウィンドウを閉じられる。
- `tmux` が起動する。確認後は `exit` で終了できる。
- tmuxで **Alt+Space**、続けて **r** を押すとウィンドウ名の変更欄が開く。
  **Esc**で取り消す。GNOMEのウィンドウメニューが開く場合はキー設定が未反映。
- `nvim` が起動して配色が反映され、`:CocInfo` で補完機能の状態を確認できる。
- 新しい端末で `python --version` が標準の `Python 3.11.15` を示す。
  プロジェクトの `.venv` を有効にした後は、その環境のPythonが優先される。

### 6. 認証と個別プロジェクトを準備する

`--with-ai` を選んだ場合は `codex` と `claude` をそれぞれ起動し、案内に沿ってログインする。
GitHubへのpushに使う認証やSSH鍵も、そのPCで別途設定する。
Gitの名前・メールアドレスはdotfilesの設定が反映されるので、必要に応じて確認する。

```sh
git config --global user.name
git config --global user.email
```

研究リポジトリ・データ・各プロジェクトの `.venv` は自動で復元しない。
必要なリポジトリを取得し、それぞれの手順に従って環境を用意する。

### 途中で失敗したとき

最後に表示された `ERROR:` と、その直前のコマンドの出力を確認する。
通信やapt・ビルドのエラーを解消した後、**手順4と同じコマンド・オプション**で再実行する。
リポジトリを削除してcloneし直す必要はない。

| 状況 | 対応 |
| --- | --- |
| `Missing scripts/bootstrap.py` | セットアップを含む版が取得できていない。移行元のpush状況と、手順2の更新を確認する |
| Gitの `make` 中に `cargo: not found`、またはrustupの `unknown proxy name` | 初回導入処理を修正した最新の `main` に更新し、同じコマンドを再実行する。Cargoの手動導入やcloneのやり直しは不要 |
| Neovimで `Plugin nvim-treesitter is not installed` | 初回起動時の読み込み順序を修正した最新の `main` に更新し、セットアップを再実行する。プラグインを手動でcloneする必要はない |
| 対応OS・XDGディレクトリのエラー | 手順1のOS・アーキテクチャと、標準の設定先を使っているか確認する |
| GNOMEの設定が保留された | GNOMEのデスクトップ端末から、`--no-desktop` を付けずに再実行する |
| 導入後も `CHECK` が残る | 不足するツールか設定差分かを確認する。設定差分は `chezmoi diff` で見られる |

導入後に自分で編集した設定を残したい場合は、再実行の前に
[普段の保存手順](#普段の保存手順)で管理元へ取り込む。
導入前へ戻したい場合は、次の[バックアップの説明](#セットアップのバックアップ)を参照する。

## 既存PCを更新する場合

sudoを使える端末では、新規セットアップと同じコマンドを実行する。
ユーザー領域だけを更新する場合は次を使う。

```sh
bash ~/.local/share/chezmoi/bootstrap.sh --user-only --with-ai
```

`--user-only` ではログインシェルを変更しない。Alacrittyとtmuxは設定から
`~/.local/bin/fish` を起動するため、新しい端末・セッションでは新版を使える。
実行中のAlacritty・Neovim・tmuxサーバーは終了させない。更新後に新しい端末を開き、
Neovimを起動し直す。tmuxは旧版サーバーが残っている間、対応するUbuntu標準の
旧クライアントへ自動で接続を切り替える。既存セッションを通常どおり終了した後は新版を使う。
既存セッションを残したまま新版を試す場合は `tmux -L updated` で別サーバーを起動できる。

Alacrittyの旧YAMLはバックアップ後に削除し、色・フォント・透過率・Shift+Enterを
`~/.config/alacritty/alacritty.toml` に統合する。旧YAMLで無効だった
`padding.dynamic_padding` は従来の見た目に合わせてfalseにする。
旧マウスのダブル／トリプルクリック閾値は新版に設定項目がないため引き継がない。

NeovimのTree-sitterは新しいmainのAPIを使い、パーサーを
`~/.local/share/nvim/site` に導入する。Python・R・Lua・Vimの構文解析とハイライト、
Rを除く対応言語のインデント、未導入言語のパーサー自動導入を維持する。

Ubuntu 22.04で更新・起動テストを行い、Ubuntu 26.04の最小環境では
パッケージ解決、主要バイナリの起動、Python 3.14でのセットアップテスト、
GNOME設定スキーマへの適用を確認した。26.04の実デスクトップでの
Wayland・日本語入力・クリップボード操作は、手順5で確認する。

## Ubuntu 26.04への移行

Ubuntu 22.04と26.04は、どちらも `main` の同じセットアップを使う。
移行用ブランチで修正したRust／Cargoの導入順序・rustupの実行名、Neovimの初回起動、
GNOMEのキー競合は両OSに共通するため、`main` に統合した。

新規インストールしたUbuntu 26.04（GNOME、x86_64）では、上の新規セットアップ手順を使う。
このPCのホーム全体や `.venv` をコピーする必要はない。必要なデータ・研究リポジトリ・認証は別途準備する。

`migration/ubuntu-26.04` を使っていたPCは、次の手順で `main` に切り替えて更新する。

```sh
git -C ~/.local/share/chezmoi fetch origin
git -C ~/.local/share/chezmoi switch main
git -C ~/.local/share/chezmoi pull --ff-only
```

セットアップが途中で止まっていた場合は、更新後に手順4と同じコマンド・オプションで再実行する。

- 26.04のGNOMEセッションは[Waylandのみ](https://documentation.ubuntu.com/release-notes/26.04/summary-for-lts-users/#wayland-session)。
  AlacrittyはWayland対応でビルドし、Neovim用には `wl-clipboard` を導入する。
- GNOME標準の[Alt+Spaceはウィンドウメニュー](https://help.gnome.org/gnome-help/keyboard-shortcuts-set.html)で、tmuxのprefixと重複する。
  セットアップではGNOME側のこの割り当てだけを外し、別のキーが登録されていれば維持する。
  元の設定は `gnome.json` に保存し、`--check` でも競合を検出する。
- OS付属Python 3.14はセットアップに使用する。普段使うPythonとNeovim用のPythonは従来どおりuvで別途導入する。
- R 4.5以降では、保留中のradianを導入せず標準Rを使う。R言語サーバーは専用ライブラリへ導入する。

最小環境での互換性確認は済んでいるが、26.04実機での通しセットアップとGUI操作は未検証。
導入後は手順5に加え、日本語入力と、Neovim・ブラウザー間のコピー＆ペーストを確認する。

## 復元するもの

| 復元するもの | 内容 |
| --- | --- |
| シェル | fish、Starship、direnv、fzf、既存のエイリアス・`.venv` 自動有効化 |
| ターミナル | tmux のキー設定、Alacritty 0.17.0、統合したTOML設定、Hack Nerd Font 3.5.1 |
| CLI | eza、bat、fd、ripgrep、bottom、Git、jq。`e` / `el` / `ea` / `eal` / `tree` は維持 |
| Neovim | 0.12.7、設定・キー設定、`lazy-lock.json` のプラグイン、CoC拡張8個、Tree-sitterパーサー |
| 言語環境 | Node 26.14.0 LTS / 同梱npm、uv / Python、IPython、pynvim、isort、R / radian、R・Lua・C/C++言語サーバー |
| GNOME | Alt+ReturnでAlacritty、Alt+BackSpaceで閉じる、CapsをCtrl、Alt+Spaceをtmux用に空ける、Mozc＋日本語配列 |
| 任意 | `--with-ai` で Codex 0.173.0、Claude Code 2.1.334。認証は各PCで行う |

バージョン・配布URL・SHA256は [setup/terminal.json](setup/terminal.json)、
CoC拡張とその依存関係は [setup/coc/package-lock.json](setup/coc/package-lock.json) に保存。
Tree-sitter CLI 0.27.2とAlacrittyはRust 1.100.1・各crateのロックファイルでビルドする。
その他の主要CLIは公式の検証済み配布物、Gitとtmuxはバージョン固定のソースを使う。
実行ファイルは `~/.local/bin`、実体は `~/.local/share/dotfiles/tools` に配置する。
Nodeは公式配布物をユーザー領域に置く。新たなNode管理ツールやYarnは必要ない。

これは現在の操作環境を復元するための構成。aptの更新版、R言語サーバーの間接依存、
IPythonの互換8系、AIツールの自動更新まで固定したOSイメージではない。
radian 0.6.6、IPython互換8系、既存Pythonランタイムは今回の更新対象から外している。
R 4.5以降（Ubuntu 26.04標準のRを含む）では、据え置きradianの依存が非互換なため、
radianの自動導入を保留する。NeovimのR REPLはradianがなければ標準の `R --no-save` を使う。
R言語サーバー0.3.22はエディタ専用ライブラリに入れ、研究用Rライブラリを置き換えない。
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
| ターミナル | 統合したAlacrittyのTOML、`.tmux.conf` |
| Git | `.gitconfig`、`.config/git/ignore` |
| Python | uv の設定、プロジェクト環境を使う `ipython` ランチャー |
| その他 | bottom の `bottom.toml` |

認証情報、履歴、キャッシュ、AI ツールの実行状態やローカル許可は対象外。
fish の `fish_variables` は自動更新される状態ファイルなので Git 管理しない。
ユーザーサービスは対象外。GNOMEの選択した設定はセットアップスクリプトが反映する。
AlacrittyはTOMLだけを管理する。旧YAMLは更新時にバックアップして削除する。

## Python のセットアップ

Python 本体と Python 製の共通ツールは uv で管理する。fish は pyenv / conda を
初期化しない。`bootstrap.sh` は以下のPython部分も自動で実行する。
Python部分だけを再実行する場合は uv とシステムRが入った状態で次を使う。

```sh
chezmoi apply
bash ~/.local/share/chezmoi/scripts/setup-python.sh
```

このスクリプトは標準 Python 3.11.15、Pygments 2.21.0、
pynvim 0.6.0、Neovimのimport整理用isort 9.0.2を用意する。
radian 0.6.6はR 4.5未満だけで導入し、既存の同バージョンは変更しない。
radianはPython 3.10.12、PygmentsとpynvimはPython 3.12.7、
isortはPython 3.11.15の独立したuv tool環境で動かす。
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

## 検証（2026-12-04更新）

- Ubuntu 22.04でバイナリを更新し、Git・tmux・Tree-sitter CLI・Alacrittyをビルド。
- 仮想画面でAlacrittyのTOML読込・フォント描画・fish起動を確認。
- Neovimの新規パーサー導入とプラグイン一式を隔離環境で確認した後、本環境でも構文解析・ハイライト・インデント・透明配色・CoC・主要キーマップを確認。
- 移行時に残ったパーサーqueryの一時パス参照を修正し、セットアップにもquery読込検証を追加。
- 既存tmux 3.2aサーバーへの3.8クライアント接続で発生したエラーを再現。互換クライアントによる接続と、3.8の新規サーバー起動を確認。
- isort 5.13.2と9.0.2で、対象5リポジトリのPythonファイル59個の整形結果が一致。
- R言語サーバーは専用ライブラリに導入。radian、IPythonランチャー、研究用環境は維持。
- Ubuntu 26.04.1の最小環境でaptパッケージ解決、主要ツール起動、Python 3.14による自動テスト、GNOME 26.04のスキーマへのキー設定適用を確認。
- Ubuntu 26.04のR 4.5.2と据え置きradianの依存には非互換があるため、その構成ではradianを自動導入しない。
- 初回導入の追加修正はUbuntu 22.04で検証。空のユーザー領域からRust／Cargoの導入とGitのビルド、空のNeovim領域から全プラグイン・パーサーの導入、再実行、通常起動の動作を確認。
- `main` 統合時にUbuntu 22.04で自動テスト9件と主要ツール・設定のチェックが成功。GNOME設定の変更はメモリ上のGSettingsで検証。

新規OS全体への通し実行、ログインシェル変更、Ubuntu 26.04実機での
Wayland・日本語入力・クリップボード操作は未検証。

```sh
GSETTINGS_BACKEND=memory /usr/bin/python3 -m unittest discover -s tests -v
bash bootstrap.sh --dry-run
bash bootstrap.sh --check --no-chsh --with-ai
nvim --headless --cmd 'let g:dotfiles_bootstrap = 1' '+lua dofile("tests/smoke-nvim.lua")'
```

Neovimの初回導入は、空の設定・データ・キャッシュ領域から別途検証する。
次のテストはネットワーク接続と導入済みのビルド用ツールを使い、固定したプラグインと
パーサーの導入、再実行、通常起動でのハイライト・CoC・キーマップまで確認する。
テスト用の一時領域は終了時に削除する。

```sh
bash tests/smoke-nvim-bootstrap.sh
```

復旧の記録・バックアップの場所は [復旧記録](docs/linux-recovery-2026-11-09.md) にある。

公式リファレンス: [日常操作](https://www.chezmoi.io/user-guide/daily-operations/)、
[add](https://www.chezmoi.io/reference/commands/add/)、
[re-add](https://www.chezmoi.io/reference/commands/re-add/)、
[forget](https://www.chezmoi.io/reference/commands/forget/)。
