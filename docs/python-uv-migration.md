# Python / uv 移行記録

2026-12-02、この Linux の日常環境を uv に移行した。
最初に日常ツールを移行し、その後、ユーザーが指定した 5 プロジェクトの環境も移行した。

## 日常環境

| 対象 | 移行前 | 移行後 |
| --- | --- | --- |
| fish の初期化 | pyenv と Anaconda の hook | 両方を削除し、ユーザーの bin ディレクトリを設定 |
| `python` / `python3` | pyenv 3.11.12 | uv の CPython 3.11.15 |
| radian 0.6.6 | pyenv 3.10.12 + user site-packages | uv tool、Python 3.10.12、依存パッケージの版を維持 |
| pygmentize 2.15.1 | pyenv 3.10.12 | uv tool、Python 3.10.12 |
| Neovim の pynvim 0.6.0 | Anaconda 3.12.7 を指すランチャー | uv tool、通常の CPython 3.12.7 |
| IPython | pyenv の shim が存在するが標準 3.11.12 では起動不可 | `uv run --no-project --with 'ipython>=8.12,<9'` ランチャー |
| isort | Anaconda 内の 5.13.2、標準 Python の shim では利用不可 | uv tool、5.13.2、Python 3.11.15 |

fish の universal 変数から `PYENV_ROOT` と pyenv の PATH 項目も削除した。
fish_variables は従来どおり Git 管理外。既存の `.venv` 自動有効化は維持した。
シェルの初期化変更は新しいターミナルから使う。

uv 全体の Python バージョン固定は設けない。全体固定が異なる版の既存 `.venv`
の選択を妨げることを検証で確認したため、プロジェクトの指定を優先する。
新しい環境は `uv venv --managed-python` で作成する。

IPython は現在の `.venv` に追加の環境を重ねて使う。`--no-project` により
プロジェクトの依存関係の同期やロックファイルの作成を行わない。
新しい Python バージョンで初めて使うときは、必要なパッケージの取得が発生する。

## 保持した旧環境

`~/Programs/Github` と `~/Programs/local` の対象ディレクトリを深さを制限して調査し、
35 個の `.venv` を確認した。最初の調査では 27 個が pyenv 配下の Python を参照していた。
内訳は Anaconda 3.12.7 が 6 個、通常の pyenv Python が 21 個だった。
後述の 5 件を移行した結果、残存するのは 22 個（Anaconda 1 個、通常の pyenv 21 個）。
Anaconda を参照する残り 1 個は `~/Programs/Github/archive/audloop/.venv`。
この調査はディスク全体の完全な走査ではない。

指定された 5 件以外の環境は保持した。`~/.pyenv` は削除・移動していない。
旧 conda 環境も保持した。また、不要にする予定の Poetry 本体の環境
`~/.local/share/pypoetry/venv` にも pyenv 3.10.12 への参照が残っている。
uv は conda の R やネイティブライブラリまで一括で移行する道具ではないため、
旧 conda 環境は利用目的と依存パッケージを確認してから扱う。
Python 2.7 や古い Python 3.7 のインストールも今回の移行対象外。

`retinomap`、`tdms-viewer`、`tiffix` の既存 uv tool 環境は、すでに uv 管理の
Python を使用していたので変更していない。これらの自作 CLI はセットアップに含めない。

旧環境を移すときは、既存環境のパッケージ情報を保存し、uv の Python で別の環境を
作って動作を確認してから切り替える。Python のシンボリックリンクだけは付け替えない。

## 指定された 5 プロジェクトの追加移行

`~/Programs/Github/` 直下の次の `.venv` を再構築した。

| プロジェクト | 維持したインストール済みパッケージ数 |
| --- | --- |
| tdms-viewer | 36 |
| tiffix | 35 |
| isrl | 51 |
| flim | 66 |
| retinomap | 63 |

全件で Python 3.12.7 を維持し、Anaconda 版から uv 管理の CPython に切り替えた。
参照先は `~/.local/share/uv/python/cpython-3.12.7-linux-x86_64-gnu`。
既存の `uv.lock` を `uv sync --locked --managed-python --python 3.12.7` で使用し、
インストール済みパッケージの名前とバージョンが全件一致することを確認した。
各プロジェクトのソース、作業途中の変更、`pyproject.toml`、`uv.lock`、
`.python-version`、Git の HEAD は変更していない。

検証用環境を先に作って比較し、その後、元の `.venv` の場所にも再構築した。
通常の `uv run --locked --offline python ...` と fish の `.venv` 自動有効化からも
uv 管理版が選択されることを確認した。

Qt の offscreen 初期化、TDMS / Parquet / 画像の読み書き、NumPy / SciPy の演算、
PyTorch の CPU 演算、Matplotlib の描画、CLI エントリポイントの import を確認した。
tiffix はダミー TIFF 3 枚を CLI で補正し、移行前後の画素データが一致した。
研究モデルの訓練・解析本体や GPU 動作は検証していない。
作業中の `retinomap.analysis.quickdff` は import 時に実データの解析と ROI 選択を
開始するため、その対話処理は比較検証の対象から除外した。コードは変更していない。

tiffix のリモートには `ae6162f` の追加修正があるが、ユーザーの指定どおり
取り込んでいない。既存の uv tool 版も再インストールしていない。

この追加移行のバックアップ先は
`~/.local/state/dotfiles/latest-project-uv-migration-backup` に記録した。
各プロジェクトの `original-venv/` に旧環境、`before-packages.json` に元のパッケージ一覧、
`smoke-before.json` / `smoke-final.json` に比較結果、`cutover.json` に移行結果がある。
旧環境の復元は元のプロジェクトの `.venv` パスへ戻して行う。
バックアップ内の起動スクリプトを直接実行しても、元の環境を再現したことにはならない。

## 再セットアップと検証

uv とシステム R の導入後、`chezmoi apply` と `bash scripts/setup-python.sh` で
Python 部分をセットアップする。スクリプトはリポジトリにのみ保存し、
chezmoi apply から自動実行しない。

検証対象:

- 新しい fish プロセスで Python の参照先と pyenv / conda hook の不在を確認。
- radian が同じシステム R 4.1.2 を使い、R 式 `1 + 1` を評価できることを確認。
- Neovim の Python リモートホストが uv 配下で起動することを確認。
- IPython から検証用 `.venv` のパッケージを import でき、元環境とロックファイルが
  変更されないことを、仮想環境の明示的な有効化あり・なしの両方で確認。
- isort の起動とサンプルの import 整理を確認。
- 最初の日常ツール移行時には、35 個の既存 `.venv` の Python 参照先が変わっていないことを確認。
  その後、上記の 5 件だけを追加移行した。
- シェル構文、再セットアップの再実行、chezmoi の差分、Git の空白エラーを確認。

これは日常ツールと実行環境の検証であり、研究モデルの解析・訓練結果を検証したものではない。

ローカルのバックアップ場所は `~/.local/state/dotfiles/latest-uv-migration-backup` に記録した。
変更前の設定・ランチャー・リポジトリは `before.tar.gz`、ディレクトリの元の権限は
`before.json`、旧環境の一覧は `project-environments.json` にある。
Python や旧 `.venv` の本体は削除していない。

参考: [uv の Python 管理](https://docs.astral.sh/uv/concepts/python-versions/)、
[uv tool の分離](https://docs.astral.sh/uv/concepts/tools/)、
[uv run](https://docs.astral.sh/uv/reference/cli/#uv-run)、
[Neovim の Python provider](https://neovim.io/doc/user/provider/)。
