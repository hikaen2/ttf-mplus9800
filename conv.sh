#!/bin/sh
#
# svg.d/*.svg のストロークをアウトライン化して work.d/ に置き、SFD を生成する。
# あわせて M PLUS 1 Code との合成フォントも作る。
# Inkscape 1.x が必要。1.2 で --verb が廃止されたため --actions を使う。
#

set -e

mkdir -p work.d compiled

cp svg.d/*.svg work.d

# 全ファイルを 1 プロセスでまとめて処理する。
# 1 ファイルにつき inkscape を 1 回起動すると 30 倍ほど遅い。
#
# selection-ungroup は 2 回必要。Inkscape 1.x の object-stroke-to-path は
# 結果のパスに -inkscape-stroke:none しか書かず SVG の stroke:none を書かないため、
# <g> に stroke が残っているとアウトライン化したパスが再度そのstrokeで描かれ、
# アウトライン化したパスがもう一度そのストロークで描かれて全グリフが 1 ドット太る。
# 2 回 ungroup して <g> ごと消しておく。
#
# 最後の path-union は旧 conv.sh の SelectionCombine 相当。重なったストロークを
# 1 本の輪郭にまとめる（'A' のカウンタなどは穴になる）。これが無いとグリフが
# 重なった別々の輪郭のままになる。union は最上位に複数のパスがある状態でしか
# 効かないので、上の ungroup 2 回とセットで意味を持つ。
actions=""
for arg in work.d/*.svg
do
    actions="${actions}file-open:${arg};select-all:all;selection-ungroup;select-all:all;selection-ungroup;select-all:all;object-stroke-to-path;select-all:all;path-union;export-filename:${arg};export-plain-svg;export-overwrite;export-do;file-close;"
done

inkscape --actions="${actions}"

fontforge -script src/createsfd.pe

# M PLUS 2 を土台に、半角を M PLUS Code Latin 50、ANK を TTF-9800 で差し替えた
# 合成フォントを作る。
# M PLUS はリポジトリに同梱してある（fonts/）。MPLUS_DIR で別のディレクトリも指せる。
MPLUS_DIR="${MPLUS_DIR:-fonts}"
if [ -f "${MPLUS_DIR}/MPLUS2-Regular.ttf" ] &&
   [ -f "${MPLUS_DIR}/MPLUSCodeLatin50-Regular.ttf" ]; then
    MPLUS_DIR="${MPLUS_DIR}" fontforge -script src/mergemplus.py
else
    echo "M PLUS 2 / Code Latin 50 が見つからないので合成をスキップ: ${MPLUS_DIR}" >&2
fi
