#!/usr/bin/fontforge -script
#
# mergemplus.py
# This file is part of TTF-9800.
#
# 3 層の合成フォントを作る。
#
#   1. 土台  M PLUS 2 Regular            漢字・かな・全角記号・全角形 U+FF01-FF5E
#   2. 半角  M PLUS Code Latin 50 Regular ラテン・記号・罫線・ブロック要素（693 グリフ）
#   3. ANK   ttf-9800.sfd                ASCII / ¥ / 半角カナ / 全角￥（159 グリフ）
#
# M PLUS 2 はラテンがプロポーショナル（A=699, i=305, M=880）で罫線も全角 1000 幅なので、
# 半角級のグリフは半角専用の M PLUS Code Latin 50 から丸ごと載せて等幅を保つ。
# Code Latin 50 は M PLUS 1 Code の半角レイヤーそのもので（693 グリフの輪郭・送り幅が
# 1 点の差もなく一致する）、半角部分の見た目は M PLUS 1 Code 版と変わらない。
#
#   fontforge -script src/mergemplus.py
#
# fontforge は拡張子で言語を切り替えるので .py で Python 実行系に入る。
# 素の python3 には fontforge モジュールが無いので必ず fontforge 経由で動かすこと。
#

import os
import sys

import fontforge
import psMat

# MPLUS_DIR は 2 本の TTF を直接置いたディレクトリ。既定はリポジトリ同梱の fonts/
# （他の相対パスと同じくカレントがリポジトリ直下前提）。別版で試すときだけ差し替える。
MPLUS_DIR = os.environ.get("MPLUS_DIR", "fonts")
BASE = os.path.join(MPLUS_DIR, "MPLUS2-Regular.ttf")
HALF = os.path.join(MPLUS_DIR, "MPLUSCodeLatin50-Regular.ttf")
SRC = "ttf-9800.sfd"
OUT = "compiled/MPLUS9800-Regular.ttf"

# Code Latin 50 のエンコード済みグリフ数。半角専用フォントなので全部載せる。
HALF_COUNT = 693

# TTF-9800 が担当するコードポイント。ASCII と ¥ は M PLUS を上書きし、
# 半角カナと全角￥は M PLUS が 1 文字も持っていないので純粋な追加になる。
# 全角￥ U+FFE5 だけは全角 1000 幅（BDF でも 16x16）。
FULLWIDTH = {0xFFE5}
TARGETS = set(range(0x21, 0x7F)) | {0xA5} | set(range(0xFF61, 0xFFA0)) | FULLWIDTH

# TTF-9800 を M PLUS の字面の大きさに合わせる倍率。1.0 = 拡大しない。
# cap height 基準では M PLUS の 'A' が 730、TTF-9800 の 'A' が 688 なので
# 730/688 ≈ 1.061 で字面が揃うが、拡大するとその分だけ字間が潰れる:
# PC-98 の字間は左サイドベアリング 1 ドット = 62.5 units がそのまま隣との隙間で、
# 1.061 では墨をセル中央へ寄せる必要があるため隙間が左右 17/18 に割れて合計 35 units、
# 16px では 0px に丸まって隣のグリフとくっつく（'H' の横棒が繋がる）。
# 字間と 1 ドット = 62.5 units のピクセル一致を優先して 1.0 にしてある。
# 拡大するとビットマップとのピクセル一致も失われる（ストローク幅 62.5 → 66.3）。
SCALE = 1.0

# TTF-9800 の墨は x 62.5..500 で右に寄っている（左サイドベアリング 1 ドット、右 0）。
# 拡大すると 500 のセルから溢れるので、拡大と同時に墨の中心を送り幅の中心へ移す。
INK_CENTER = (62.5 + 500.0) / 2.0
CELL_CENTER = 250.0
WIDTH = 500
FULL_WIDTH = 1000


def die(msg):
    sys.stderr.write("mergemplus: %s\n" % msg)
    sys.exit(1)


for path in (BASE, HALF):
    if not os.path.exists(path):
        die("M PLUS が見つからない: %s (MPLUS_DIR で指定できる)" % path)

src = fontforge.open(SRC)
if src.em != 1000:
    die("%s の em が %d。M PLUS と揃えるため createsfd.pe は ScaleToEm(875, 125) である必要がある"
        % (SRC, src.em))

# 拡大するときだけ、拡大してから墨の中心をセルの中心へ移す。ベースライン y=0 は動かさない。
# SCALE = 1.0 では何もしない。この式は倍率 1 でも墨を 31.25 units（半ドット）左へ寄せてしまい、
# それだけで 62.5 units のグリッドからずれて 16px のピクセル一致が壊れるため。
if SCALE != 1.0:
    mat = psMat.compose(
        psMat.translate(-INK_CENTER, 0),
        psMat.compose(psMat.scale(SCALE), psMat.translate(CELL_CENTER, 0)))
    for g in src.glyphs():
        g.transform(mat)

for g in src.glyphs():
    g.width = FULL_WIDTH if g.unicode in FULLWIDTH else WIDTH

base = fontforge.open(BASE)
if (base.em, base.ascent, base.descent) != (1000, 880, 120):
    die("M PLUS 2 の em/ascent/descent が想定と違う: %d/%d/%d (期待 1000/880/120)"
        % (base.em, base.ascent, base.descent))

# base[int] はエンコーディングスロット参照でコードポイントとは限らないので、
# コードポイント → グリフの対応表を自前で作る。
umap = {}
for g in base.glyphs():
    if g.unicode >= 0:
        umap[g.unicode] = g

# 半角セットを載せる。ANK の差し替えより先に走らせて、ASCII は TTF-9800 側で上書きさせる。
# Code Latin 50 のコードポイントはすべて M PLUS 2 側にもあるので実際には全部が上書きになる。
half = fontforge.open(HALF)
if (half.em, half.ascent, half.descent) != (1000, 800, 200):
    die("Code Latin 50 の em/ascent/descent が想定と違う: %d/%d/%d (期待 1000/800/200)"
        % (half.em, half.ascent, half.descent))

# 結合文字（U+0300 系、幅 0）は載せない。位置合わせは M PLUS 2 側の GPOS が持っている。
hmap = {}
for g in half.glyphs():
    if g.unicode >= 0 and g.width != 0:
        if g.width != WIDTH:
            die("Code Latin 50 の U+%04X が幅 %d（500 か 0 のはず）" % (g.unicode, g.width))
        hmap[g.unicode] = g
halfcps = sorted(hmap)

# これから上書きするグリフを参照している M PLUS 2 側の合成グリフを、先に実体化しておく。
# 全角形 U+FF21 などは半角ラテンを x+150 ずらして参照する合成グリフで、しかも
# USE_MY_METRICS が付いているものは送り幅まで参照先に追従する。放っておくと
# 差し替えた PC-98 の字形が全角形に流れ込み、送り幅も 500 になってしまう（52 グリフで発生した）。
# 深い入れ子は、参照先を先に実体化しておけば元の字形が焼き込まれるので 1 周で足りる。
victims = set()
for cp in halfcps + sorted(TARGETS):
    if cp in umap:
        victims.add(umap[cp].glyphname)
flattened = 0
for g in base.glyphs():
    if g.glyphname in victims:
        continue
    if any(ref[0] in victims for ref in g.references):
        g.unlinkRef()
        flattened += 1

imported = []
for cp in halfcps:
    g = hmap[cp]
    dst = umap.get(g.unicode)
    if dst is None:
        dst = base.createChar(g.unicode, g.glyphname)
        umap[g.unicode] = dst
    # 693 個中 332 個が合成グリフ。参照のまま運ぶと M PLUS 2 側の別形状のグリフを
    # 参照してしまうので、実体化してから運ぶ。
    g.unlinkRef()
    half.selection.select(g.glyphname)
    half.copy()
    dst.clear()
    base.selection.select(dst.glyphname)
    base.paste()
    dst.width = WIDTH
    imported.append(dst.glyphname)

if len(imported) != HALF_COUNT:
    die("移植した半角グリフが %d 個（期待 %d）" % (len(imported), HALF_COUNT))

replaced = 0
added = 0
touched = []
for g in src.glyphs():
    if g.unicode not in TARGETS:
        continue
    dst = umap.get(g.unicode)
    if dst is None:
        dst = base.createChar(g.unicode, g.glyphname)
        added += 1
    else:
        replaced += 1
    src.selection.select(g.glyphname)
    src.copy()
    dst.clear()
    base.selection.select(dst.glyphname)
    base.paste()
    dst.width = FULL_WIDTH if g.unicode in FULLWIDTH else WIDTH
    touched.append(dst.glyphname)

if replaced + added != len(TARGETS):
    die("差し替えたグリフが %d 個しかない（期待 %d）。svg.d が欠けていないか確認すること"
        % (replaced + added, len(TARGETS)))

# 移植・差し替えしたグリフのヒントは打ち直す。TrueType の命令列は元フォントの cvt を
# 参照するので、ttf-9800.sfd や Code Latin 50 で打ったものを M PLUS 2 に貼り付けても使えない
# （SCALE != 1.0 なら拡大でヒント位置もずれる）。
# M PLUS 2 由来のグリフには触らない（あちらのヒントをそのまま残す）。
rehint = sorted(set(imported) | set(touched))
base.selection.select(*rehint)
base.autoHint()
base.autoInstr()

# 合字グリフは M PLUS 2 の字形のままなので、PC-98 の文字列に M PLUS 顔の合字が混ざる。
# liga は既定 ON なので必ず消す。dlig は既定 OFF だがついでに消しておく。
# kern は M PLUS 2 だけが持っている（約 9000 ペア、ASCII の 56 グリフが参加）。
# 半角級はすべて幅 500 の等幅に置き換えてあるのでカーニングは不要かつ有害。
dropped = []
for lookup in list(base.gsub_lookups) + list(base.gpos_lookups):
    info = base.getLookupInfo(lookup)
    if any(feature[0] in ("liga", "dlig", "kern") for feature in info[2]):
        dropped.append(lookup)
for lookup in dropped:
    base.removeLookup(lookup)

# OFL 1.1 なので M+ の著作権表示は残したまま TTF-9800 の分を足す。
# name ID 13/14（ライセンス本文と URL）は sfnt_names を触らなければ M PLUS 由来のものが残る。
base.familyname = "M PLUS 9800"
base.fontname = "MPLUS9800-Regular"
base.fullname = "M PLUS 9800 Regular"
base.weight = "Regular"
base.version = "001.000"
base.copyright = (
    "Copyright 2021 The M+ FONTS Project Authors "
    "(https://github.com/coz-m/MPLUS_FONTS)\n"
    "Copyright 2026 Suzuki Taro (TTF-9800)")

# 行間 0。純 PC-98 版と同じ ascent 875 / descent 125（= 14 ドット / 2 ドット）にして、
# 行送りを em ちょうど（16px 描画で 16px）にする。M PLUS 2 の既定は hhea 1160/-288。
# 罫線は Code Latin 50 由来（ink -260..975 = 行送り 1235 前提）なので、行間 0 では
# 上下の行と重なって描かれる。
# hhea / OS/2 typo / OS/2 win の 3 組すべてを揃える（参照する組が環境ごとに違うため）。
# 漢字は ink -112..851、かなは -92..878 なのでほぼ収まるが、罫線（-260..975）と
# アクセント付きラテン（-270..1213）はこの枠から出る。行間が縮む分だけ隣の行と
# 重なって描かれる（罫線の縦線は重なっても繋がったまま）。GDI 系のように
# usWin* で切り詰める実装ではそこが欠けるが、行間 0 を優先する。
ASCENT = 875
DESCENT = 125
base.os2_use_typo_metrics = True
base.hhea_ascent_add = 0
base.hhea_descent_add = 0
base.os2_typoascent_add = 0
base.os2_typodescent_add = 0
base.os2_winascent_add = 0
base.os2_windescent_add = 0
base.hhea_ascent = ASCENT
base.hhea_descent = -DESCENT
base.hhea_linegap = 0
base.os2_typoascent = ASCENT
base.os2_typodescent = -DESCENT
base.os2_typolinegap = 0
base.os2_winascent = ASCENT
base.os2_windescent = DESCENT

base.generate(OUT)

sys.stderr.write(
    "mergemplus: %s を生成 (半角移植 %d, ANK 差し替え %d / 追加 %d, "
    "参照を実体化 %d, ヒント打ち直し %d, 削除した lookup %d)\n"
    % (OUT, len(imported), replaced, added, flattened, len(rehint), len(dropped)))
