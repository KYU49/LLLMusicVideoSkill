---
name: anime-motion
description: 楽曲・歌詞・キャラクターの個性に合わせ、カメラと体が立体的に大きく動くアニメ動画・MV・場面を作る (寄り引き、目や手のアップ、回り込み、疾走・跳躍・静かな語り。MiniMax-H3 で撮り、切り抜いて図形と文字に重ね、1本につなぐ)。性別・衣装・ジャンル (ロック、ポップ、バラード、アイドル、宣伝等) を問わずどのキャラクターにも使える。アニメ系の動画・MV・宣伝動画・動くアニメの場面を作る、または直すよう頼まれたときだけ使う。動画を作らない用事 (コード、文章、静止画だけ、質問) では読み込まない。
---

# 大きく動くアニメ動画・MVの作り方

設定画が2枚あれば、どのキャラクター・どの楽曲ジャンルでも、曲と歌詞に寄り添って立体的に動く場面を安定して撮れるようにする手順。この1枚で完結する。
**ポーズも演出も固定ではない。曲調・歌詞・人物の性格と性別に合わせて場面ごとに新しく考え、見本をそのまま写さない。**

- 動画の生成は MiniMax-H3 を使う。
- 道具 (小さな Python) は「道具を作る」を見て、最初に作業フォルダへ作る。
- `~/.claude/anime-motion.local.md` があれば最初に読む。使う人の道具の場所・好み・禁止事項を書く所で、この文書より優先する。

## 必要なソフトと配布元

| 道具 | 元のレポジトリ | 使い道 |
|---|---|---|
| h3-creator-studio | https://github.com/animede/h3-creator-studio | 生成の受付。画面と API は `http://127.0.0.1:8700`。別の場所なら環境変数 `H3_URL` |
| MiniMax-H3 | https://github.com/MiniMax-AI/MiniMax-H3 / https://huggingface.co/MiniMaxAI/MiniMax-H3 | 動画 (`h3.ref2va`)。参照モード用の重みが要る |
| MiniMax-H3-Image | https://github.com/MiniMax-AI/MiniMax-H3-Image / https://huggingface.co/MiniMaxAI/MiniMax-H3-Image | 静止画の描き直し (`h3image.edit`) |
| FFmpeg 7 以上 | https://github.com/FFmpeg/FFmpeg (Windows 版 https://github.com/GyanD/codexffmpeg の full) | 書き出し。歌う場面には `rubberband` 入りの版が要る |
| Rubber Band | https://github.com/breakfastquay/rubberband | 声の高さを変えずに長さだけ変える (FFmpeg の中) |
| OpenCV | https://github.com/opencv/opencv-python | 切り抜き、追跡、描画 (`uv` が自動で入れる) |
| uv | https://github.com/astral-sh/uv | Python を環境ごと動かす |
| 太い書体 | 例 https://github.com/notofonts/noto-cjk 、https://logotype.jp/corporate-logo-font-dl.html | 画面の文字 (バラード等では細め・明朝系も可) |

動作の目安: NVIDIA の GPU、メモリ16GB。動画1本2分弱、静止画1枚20〜30秒 (最初の1枚は読み込みで数分)。
無い物を入れるときは、先に名前・配布元・大きさを伝えて了解を得る。利用条件は配布元で確かめる。
既に入っている物は、今の設定・作品・入れた場所を変えずに使う。

## 質を決めている11のポイント

どれか1つでも抜けると、水準が落ちる。

1. **出だしの絵を渡さない。** 渡すのは設定画 (`sheet.png`: 正面と後ろを1枚に並べた表) と顔のアップ (`face.png`) の2枚だけ。構図を決めた絵を渡すと、その構図のまま動かない。
2. **顔の参照画 (`face.png`) で作画品質を決める。** VRM やフラットな立ち絵をそのまま `face.png` にすると動画全体がその平坦な塗りに引っ張られる。劇場版アニメ品質を狙うなら、まず元絵から `h3.ref2i` で**マイク・文字・エフェクトの無い高密度セル画調ポートレート (`#3CF028` 背景)** を作って `face.png` に渡す。
3. **0.0〜5.1秒を1〜5区間に割り、区間ごとに「体」と「カメラ」の両方を書く。** 片方だけだと平らになる。短尺 (1〜1.5秒) で使うカットは往復させず片道で決め切る。
4. **大きさを変える＋頭上余白と下端固定。** 顔・目・手のアップと腰上・膝上の引きを必ず混ぜる。引きは `knee-up framing with generous bright green space above hair crown` を指示し、合成で腰切り素材を使うときは `anchor: "bottom"` で下端断面が空中に浮くのを防ぐ。
5. **立体で動かす＋3層Z軸合成。** 手前は大きく奥は小さく、腕が顔の前を横切り、胸と腰がねじれる。合成側でも背景 (`z_tunnel`/`z_grid`)・キャラ (`cam` リグ)・手前 (`fg_z`) の3層で奥行きを付ける。
6. **遅れて動く。** 腰→肩→肘→手首→頭→髪・服の順。行き過ぎて戻る。
7. **スローで撮って速く見せる。** 指示文で高速度撮影と書き、1.6〜2.5倍で再生する。普通の速さで撮ると絵が溶ける。
8. **1場面につき3本以上撮って選び、1コマずつ見て崩れたコマを抜く。** 撮りっぱなしでは出さない。
9. **全カットに物理・視線・歌詞上の蓋然性を持たせる。** 理由のない回転・蹴り・ポーズ変更は入れない。立ち止まって正面を向く場面にも「訴えかけるメッセージだから正対する」等の必然性を与える。楽器・小道具カットは無声区間 (休符・間奏) にのみ入れ、歌唱中に重ねない。
10. **「1フレーズ＝1意図」と文字の連動。** 同じ歌詞句の中で意味の繋がりない別画角へ乱発切り替えしない。カットを切り替える直前 (`until`) に前の歌詞文字を消し、次カットへ持ち越さない。
11. **隣の場面と似せず、曲・歌詞と一致させる。** 曲の静動と歌詞の意味に合わせて動き・姿勢・配色・カット長を選ぶ。

## 手順

作業は新しいフォルダで行い、道具は最初に「道具を作る」のとおりに用意する。Python は全部これで動く:

```
uv run --with numpy --with opencv-python-headless --with pillow python <道具>.py …
```

### 0. 曲・歌詞・人物を読み解く (撮る前)

台本を書く前に、次の3つを言葉で整理する。

1. **曲と歌詞の流れ**: ジャンル (ロック・ポップ・バラード・EDM・ラップ等)、BPM、構成 (Aメロ・Bメロ・サビ・間奏・落ちサビ・アウトロ)、歌詞が表す感情やキーワード (走る、叫ぶ、迷う、寄り添う、静かに見つめる等)。
2. **人物の個性**: 性別・体格・代名詞 (`he/him`, `she/her`, `they/them`)、年齢感、性格 (クール・熱血・気だるげ・明るい・内省的)、服の揺れ方 (長いコート、ジャケット、スカート、パーカー、制服、和服等)。
3. **小道具と姿勢の必然性**: **歌詞や曲の世界観に無い小道具 (傘・椅子・武器など) を、バリエーションのためだけに無理に出さない。** 立つ・歩く/走る・振り返る・しゃがむ/跳ぶ・座る・寄りかかる・寝る等の姿勢は、その歌詞のその行に意味があるものだけを選ぶ。

### 1. 設定画を用意する

| 絵 | 大きさ | 中身 |
|---|---|---|
| `sheet.png` | 1088x704 | 正面全身と背面全身を横に並べる |
| `face.png` | 高さ512以上 | 正面の顔から胸まで |

背景は2枚とも1色。ふつうは緑 `#3CF028`。**緑が目立つ人物 (緑の髪・服・目・飾り) は青 `#2848F0`** にし、台本の `screen` を `blue` にする。

- 絵が1枚も無い: 台本の `who` から、`h3image.edit` で設定画を4枚ほど作って選ぶ。背景色で塗っただけの 1088x704 の絵を1枚目に渡し、「この紙に、同じ人物を2回、左に正面・右に真後ろ、頭から靴まで、腕を少し離してまっすぐ立つ姿で描く。同じ背丈。背景は1色、影・床・ふちの光なし。文字・色見本・余分な顔なし」と英語で頼む。
- 正面の絵だけある: その絵を2枚目に渡し、「顔・髪・服・色・頭身をそのまま写す」と足す。後ろの絵もあれば3枚目に。
- **T ポーズの立ち絵しかない場合**: そのまま並べると腕が横に広がったままになりやすいので、`h3image.edit` で腕を自然に下げた立ち姿 (A ポーズ) の `sheet.png` を作る。顔が変わる場合は、元の正面絵から顔を切り抜いて合わせると似る。
- **顔のアップ (`face.png`) は作画タッチを揃える要。** 元の正面絵から切り抜くと顔は似るが、元の絵が3Dやフラット塗りの場合は動画全体の質感もフラットになりやすい。劇場版アニメ調へ引き上げたいときは、表情豊かな公式イラスト等と `sheet.png` を `h3.ref2i` に渡し、マイク・手・文字などを省いた清潔な `#3CF028` 背景のアニメ風顔〜胸アップ (`face_pro.png`) を1枚作って採用すると表現力が飛躍的に上がる。生成結果の目元・ほくろ・輪郭が別人に変わる場合は採用しない。
- **理由なく頬を赤らめない (`face.png` とグレーディング):** 照れ・感情的な必然性が無い限り（特に男性キャラ等では）、`face.png` や元絵にうっすらチーク・頬の赤みがあると動画生成で不自然な赤面に増幅されやすい。作成時にチーク無しの均一な肌色（clean neutral matte skin, no cheek blush）で揃え、`noir_red` 等の色残しでも明るい肌色が赤く拾われないよう設計する（既存素材に赤みが乗った場合は合成の `deblush: true` で抑えられる）。
- **間奏・決め用の静止画キーカット (`h3.ref2i` → `h3.fl2va`)**: 目元の強調や楽器・小物の超精密インサートは、`h3.ref2i` で狙った構図・照明の1枚絵を完成させ、`h3.fl2va` (`i2v`) で微細な風や手元の動きだけを付けると破綻なく最高品質のカットになる (`screen: "none"` でそのまま使うことも可)。
- 透明の絵は、背景色で塗った紙に重ねる (ふちに暗い縁取りを残さない)。
- 背面が無いと、振り向いたとき後ろ姿が作り話になる。
- **設定画は、撮る前に頼んだ人に見せて決める。**

### 2. 構成と緩急を設計する (撮る前)

曲のセクション (Aメロ・Bメロ・サビ等) とボーカルの入り・休みを測ったうえで、場面ごとの流れを組み立てる。**続く場面で構図・カメラ・感情が同じ調子にならないよう見返す。**

| 場面 | 歌詞・区間 | 狙い・姿勢 | カメラの向き | 地の色・雰囲気 |
|---|---|---|---|---|

- **カットの長さに緩急をつける**: `speed` (1.6〜2.5倍) の都合で全場面を 2.3〜3.0 秒の均等割りにしない。1本の撮影クリップを丸ごと使う場面と、前半・後半を別カット (`from` 指定) にして **0.8〜1.5 秒の短いキメカットを連打する場面** を混ぜると、サビ前や言葉の跳ねる所で一気に疾走感が出る。
- **同じカメラの呼吸を続けない**: 全場面で「寄り→引き→寄り」の往復をすると単調になる。「引きから一気に寄り切る（片道）」「大アップで表情と目線だけ見せる」「横へ抜ける」など方向を変える。
- 回転・背中・手のひらなど目立つ仕掛けは、ここぞという箇所に絞って効かせる。
- 長い動画では静かな間（バラードなら多め、ロックやポップでも 1〜2 割ほど）を置くから、サビや山場の大きな動きが引き立つ。短い動画 (15秒まで) は全部動かしてよい。

#### 音合わせ・リズム同期のコツ

1. **声だけのトラックを用意し、耳ではなく数字で境界を測る:** ボーカル単体トラック (無い場合は音源分離した音声) から `0.025〜0.05秒` 刻みの音量 (RMS) と短い区間切り出し・`0.25秒` クリック入り確認を行い、**各フレーズの歌い出し／歌い終わり・息継ぎの無音区間・連続歌唱中の単語の切れ目** をすべて秒単位で書き出してからタイムラインを組む。思い込みで 1 箇所の長さを誤ると、後ろのフレーズと歌詞が連鎖してズレる。
2. **撮影用 `start` と再生 `speed` の逆算:** 撮影は常に `124コマ (5.167秒)` 固定のため、合成で使いたい長さ `len` に合わせて `speed = 5.167 ÷ len`（または余白込みでやや短めの `speed`）を選び、台本の `start` から声を切り出して `shoot.py` へ渡す。語尾のロングトーン中に無文字の間奏カットへ切り替えないよう、歌唱終了点 (`0.05s` の余韻) まで同じカット／文字を持たせる。
3. **トランジション (`cut`) は「新カットの冒頭 0.25 秒」に重なる:** `compose.py` の `bar` / `slice` / `iris` / `glitch` は次の場面の `0.00〜0.25秒` の上に被る。歌唱ジャストで場面を変えると最初の一語がワイプに隠れるため、**カット切り替わり自体を歌い出しの `0.12〜0.20秒` 手前に置く** か、瞬間的に合わせたい箇所では **`cut: null`（直切り）** にする。
4. **歌詞文字と `bpm` の両方を拍に合わせる:** 文字は入りアニメ分の遅れを見越して歌唱開始の `0.12〜0.18秒` 手前に `at` を置き（前句が終わっていないなら早出ししすぎない）、背景・カメラの `pump` / `shake` は実測した正確な `bpm` を基準に動かして絵と音を噛み合わせる。

### 3. 台本 (JSON) を書く

下の「台本の見本」と同じ形で作る。英語で書く。

| 項目 | 中身 |
|---|---|
| `noun` `pronouns` | 人物の呼び方と代名詞。例 `"young man"`, `["he","him","his"]` / `"young woman"`, `["she","her","her"]` / `"person"`, `["they","them","their"]` |
| `who` | 見た目を1文で。髪型と色の移り変わり、目、ほくろ・飾り、服、手、靴。**小物は形・色・数まで** (exactly one …)。帽子や眼鏡が無いときは `with no hat and no glasses` 等と明記すると勝手に出にくい |
| `keep` | 変えてはいけない物の並び (顔・ほくろ・髪色・服・靴・帽子無し等) |
| `trail` | 体に遅れて揺れる物 (髪、コートの裾、ジャケット、袖、マフラー、スカート、しっぽ等) |
| `fist` | 手を握ったままにする文。手袋・袖口・素手などはその人物に合わせる |
| `screen` | `green` か `blue` |
| `style` | 画風を変えたいときだけ (写実寄り、水彩調、太線など) |
| `scenes.<名前>.move` | 動き。書き方は「動きと指示文」 |
| `scenes.<名前>.fist` | 手を開かない場面は true |
| `scenes.<名前>.speed` | 何倍で再生するか。5.167 ÷ 使う長さ(秒)。1.6〜2.5 に収める |
| `sheet` `face` | 設定画と顔のアップのファイル |
| `sing` `start` / `voice` | 歌う・話す場面なら true と、声の何秒からか / 声だけの音声ファイル (ボーカル単体トラック) |

### 4. 撮る

```
shoot.py 台本.json 11,12,13 場面A 場面B
```

- 1088x608、124コマ、24コマ/秒で固定。先に `--dry` で指示文を読み返す。
- GPU のメモリ16GBで1本2分弱。重い生成をほかと同時に動かさない。
- 長尺を作るときは、まず代表的な 2〜3 場面だけ先に撮って顔・背景色・リップシンク・頭上余白を確かめてから残りを撮る。
- **ひとり描写と「否定語」の罠**: `"never a second person"` / `"zero extra figures"` といった否定語（特に `sheet.png` を抜いた単体参照時）を入れると、モデルが単語に反応して逆に2人目や群衆を生むことがある。基本は `[sheet.png, face.png]` の2枚参照を保ち、`One lone <who> alone in the frame` のような肯定文で書く。
- 迷う場面は、指示文を2案にして各3本撮るほうが、1案で6本より当たりやすい。

### 5. 選ぶ

```
contact.py takes/場面A_11.mp4 a.png 0 123 12 6
```

一覧を実際に開いて見る。**1つでも当てはまれば不採用:**

- 背景が1色でない (景色、部屋、星、光の筋、暗い色)。設定画の色より白っぽくくすんでいる (抜きにくい)。冒頭に設定画そのものが重なって写っている
- 指示と違って背中を向けた、回った、T ポーズのように両腕を横に広げたまま固まっている
- 顔が別人。髪の色の並びが違う。ほくろや飾りが消えた・勝手に帽子などが増えた
- 大きく写る手の指が5本でない。腕が3本。首・腰が離れている
- 腕の付け根が肩につながっていない (襟や上着の後ろから腕だけ出ている)。脇の下に切れ端がある
- 両手が触れて、指が混ざっている
- 狙いでない部位 (脚など) が主役の構図になっている
- 大きさが最初から最後までほとんど同じ (静かな場面で意図して寄る場合を除く)

残った中から、**一番大きい絵と一番小さい絵の差**、頭の角度の変わり方、曲・歌詞の感情に合った表情で選ぶ。

### 6. 1コマずつ直す

`contact.py … 0 123 1 10` で全コマを見る。手は `--box x,y,幅,高さ` で拡大して数える。

| 崩れ | 直し方 |
|---|---|
| 腕が二重、輪郭が溶けた、指が増えた、冒頭に不要な腕が写った | そのコマを `bake.py` で抜く。前後7コマの良い絵へ時間を配り直す。1か所で続けて14コマまで。それより長ければ撮り直すか `map` の開始位置をずらす |
| 緩急が足りない | `bake.py` の `map`。決めの前後をゆっくり、移動を速く。**歌う・話す場面では使わない** (口がずれる) |
| 小さい部品だけ溶けた、腕の付け根がおかしい | 撮り直さずそこだけ貼り替える (「部品だけ直す」) |
| 手が何度撮っても6本 | 指示を直す。小さく写る開いた手は6本になりやすいので `fist` にする |

```
bake.py 入力.mp4 出力.mp4 '{"bad":[48,49,50],"map":[[0,0],[0.3,30],[0.54,64],[1,123]]}'
```
(Windows の PowerShell 等で引数内の引用符が剥がれる場合は、同じ JSON をファイルに保存してパスを渡せるように `bake.py` を作っておくと安全。)

124コマのうち20コマほど抜くのは普通。

### 7. 重ねてつなぐ

「画面を組む」の項目で並びを書き、`compose.py` で1本にする。

```
compose.py 並び.json 確認.png still 0 0.3 1.2    場面0の、0.3秒と1.2秒の静止画
compose.py 並び.json 完成.mp4
```

別の編集ソフトで使うときは、切り抜いて透明つきの .mov (ProRes 4444、`yuva444p10le`) で出す。

### 8. 仕上がりで検査する

```
check.py 完成.mp4 [前の版.mp4] [--audio 元の曲]
```

部品でなく、つないだ後の動画で行う。直した後は前の版と比べ、触っていない場面が変わっていないことも見る。

| 見ること | 合格 |
|---|---|
| 退屈・単調・浮遊になっていないか | キャラが中央固定・同じサイズばかりでないか。カット尺に緩急があるか。腰切り素材が `anchor: "bottom"` 無しで空中に浮いていないか |
| 蓋然性・フレーズ連続性 | 全カットの動き・視線・小道具・無声間奏に歌詞上の理由があるか。1句の途中で意味なく別画角へ飛びすぎていないか。ワイプ前に前句の文字が消えているか |
| 歌詞・曲調との一致 | 動き・カットの長さ・配色・背景・文字の出し方 (`pop`/`slam`/`slide`/`fade`) がその曲のジャンルと歌詞に合っているか |
| 頭上切れ・二重ズーム・指腕首腰 | `sc.scale * cam.scale` の総倍率で頭・目が切れていないか。大きく写る手は5本か握り手。寄り引きの途中も見る |
| 文字 | 出ている間ずっと読め (背景や暗い髪・暗色エフェクトと同化しない)、目・口・手にかからない |
| 口 | 声とのずれ60ミリ秒以内 |
| 音 | 渡された曲と長さが同じ、ずれ0 (または端数1〜2フレーム以内) |
| 黒画面・止まり | 0.5秒以上なし |
| 点滅 | 画面全体の明暗の往復が1秒に3回未満。人物が大きく動くだけで面積の値は上がるので、目でも見る |

一部しか見ていないときは、そのとおり報告する。

### 台本の見本

書き方の見本。人物・性別・曲調・動きは、作る曲に合わせて新しく組み立てる。

```json
{
 "noun": "young man",
 "pronouns": [
  "he",
  "him",
  "his"
 ],
 "screen": "green",
 "who": "an adult anime young man in his twenties with dark messy short hair, sharp amber eyes, a thin silver necklace, an open charcoal knee-length coat over a dark burgundy shirt, slim black pants and dark brown boots, with no hat and no glasses",
 "keep": "the same face, hair, eyes, silver necklace, open charcoal coat, dark shirt, black pants, brown boots and body proportions, with no hat",
 "trail": "Hair and open coat tails",
 "fist": "From the first frame to the last both of his hands stay balled into tight fists: the hands never open, no finger is ever stretched out or spread, no open palm is ever seen.",
 "sheet": "sheet.png",
 "face": "face.png",
 "voice": "vocal.wav",
 "scenes": {
  "chorus_sprint": {
   "speed": 1.9,
   "fist": true,
   "sing": true,
   "start": 38.4,
   "move": "0.0-1.1s: he is small and far away; he sprints straight toward the camera while the camera dashes head-on toward him, coat streaming behind. 1.1-2.5s: his size rapidly fills the frame as his shoulders twist with each stride. 2.5-3.8s: he plants his front boot and slides to a sharp stop, hair and coat overshooting forward. 3.8-5.1s: the camera overshoots slightly then glides back into a tight tilted close-up of his burning eyes, singing hard. Never turns his back."
  },
  "bridge_railing": {
   "speed": 1.75,
   "fist": true,
   "sing": true,
   "start": 24.0,
   "move": "<Subject 1> leans against one plain dark wooden waist-high railing the whole time. 0.0-1.2s: chest-up shot from his right side resting both forearms casually on the railing, looking nostalgically ahead. 1.2-2.7s: the camera pulls back to a knee-up three-quarter view as he pushes off the railing, straightening his spine and turning toward the lens. 2.7-4.0s: he steps forward beside the railing, shoulders rolling back, coat swaying softly. 4.0-5.1s: the camera glides into a warm tilted three-quarter chest-up, intense yearning expression."
  },
  "quiet_breath": {
   "speed": 1.65,
   "fist": true,
   "sing": false,
   "move": "0.0-1.2s: extreme close-up from slightly below of his lowered head, bangs shadowing his eyes as he grips his coat collar lightly with one closed fist and exhales slowly. 1.2-2.8s: the camera pulls diagonally upward to a waist-up shot as he lifts his chin and relaxes his shoulders. 2.8-4.0s: the camera glides smoothly forward while he turns his gaze slowly toward the lens. 4.0-5.1s: settles into a crisp slightly tilted close-up, calm determined expression. Never stretches both arms out sideways."
  }
 }
}
```

## 動きと指示文

例では `he / him / his` や `they / them / their` を使ってある。人物に合わせて `she / her / hers` 等に置き換える。

指示文は英語で書く (日本語より動きの順序が守られる)。`shoot.py` が、画風・立体・1色の背景・スロー・口の決まり文を前後に付けるので、`move` には動きだけを書く。

### 考える順番

1. **この場面で伝えたい歌詞の感情と、大きく見せたい物を1つ決める。** 目、拳、指先、横顔、表情、髪のうねり、衣装の翻り、あるいは曲に本当に必要な楽器や小物。
2. **それを大きく見せる瞬間を、最初か途中か最後のどこに置くか決める。**
3. **そこへ行く/そこから離れる道を、体とカメラで作る。** 体が右へねじれるならカメラは左へ、体が沈むならカメラは上がる、のように逆向きにすると立体に見える。
4. **最後の絵を決める。** 向き (左斜め・右斜め・横顔・見上げ・見下ろし)、傾き、表情。書かないと、どれも正面の顔アップで終わる。

### 区間の割り方

5.1秒を1〜5区間に割る。1区間は0.8〜1.8秒 (2倍速で約0.4〜0.9秒)。**全場面で「寄り→引き→寄り」と往復させる必要はない。** 引きから一気に寄り切る片道、大アップのまま感情と目線だけで見せる場面、余韻でゆっくり引く場面などを混ぜるとカットに緩急が生まれる。再生が2秒以下の短いカットとして使う場合は、その区間だけで成立するようシンプルに書く。

| 役目 | 長さ | 書くこと |
|---|---|---|
| つかみ | 0.8〜1.2秒 | 部位の大アップ、または遠くの小さな姿。何が画面のどれだけを占めるか |
| ため | 0.5〜1秒 | 反対側へ引く、沈む、縮む、息を吸う |
| 解放 | 0.8〜1.5秒 | 腰→胸→肩→腕の順にほどける。手前を通る物が一瞬巨大になる |
| 決め | 1.2〜1.5秒 | 寄るか引くかして止まる。髪と服が遅れて収まる。歌詞に合う表情 |

### 部品の一覧

組み合わせて曲と人物に合う動きを作る。同じ組み合わせを1本の動画の中で2度使わない。

**つかみ**
- 目: `extreme close-up of one eye behind [his/her/their] bangs, the lashes lifting`
- 拳: `extreme close-up of [his/her/their] clenched right fist ... four curled fingers, sharp eyes just behind it`
- 肩の後ろ: `extreme close-up of hair and shoulder from behind, sliding past the lens`
- 腕で遮る: `eyes shadowed behind one raised forearm held across the brow, then sweeping the arm down`
- 真上: `bird's-eye view from straight above: the top of the head is huge and close to the lens, shoulders much smaller below it`
- 遠く: `[he/she/they] is small and far away; strides straight toward the camera while the camera dashes head-on at the same time`

**カメラ**
- 一気に引く: `the camera flies backward in one long smooth pull to a waist-up shot`
- 潜って見上げる: `the camera drops down to knee level and looks steeply up` (スカートの人物では腰の高さまで)
- 上から降りる: `the camera dives down very close by the bangs and one eye`
- 回り込む: `the camera circles from [his/her/their] left front to right front` (背中を見せない回り込み)
- 腕に沿う: `the camera rises along the raised arm and glides in to the face`
- 部位へ寄る: `the camera zooms in on that hand until it is huge in the foreground`
- 行き過ぎて戻る: `the camera overshoots, bounces back a little`
- 静かに寄る (バラード・間奏): `the camera glides smoothly forward in one unhurried push`

**体**
- ねじり: `shoulders twist first, hips follow, head turns last`
- 弓なり: `throws upper body far over to the left like a bow being bent, shoulder first, head following`
- 投げる・振る: `closed fist swings over and forward in a huge pitching arc, passing large and close by the lens`
- 突き上げ: `uncoils like a spring ... the fist shoots up past the lens and high above the head`
- 覆いかぶさる: `bends down from the waist over the low camera until the face hangs large in the upper frame`
- 体重を移す: `throws weight onto one hip, one shoulder dropping toward the lens`
- 襟や胸を握る: `grips [his/her/their] coat collar / chest over the heart, then bursts shoulders open`

**姿勢** (曲・歌詞・人物の性格に合うものだけを選ぶ。立ち姿ばかりにせず、無理な小道具も入れない)

| 姿勢 | 書き方の例 | 気をつけること・合う曲調 |
|---|---|---|
| 立つ・重心移動 | `throws weight onto one hip, elbows bent naturally near ribs` | 腕が横に伸びた T ポーズになりそうなときは `elbows bent naturally, never stretches both arms out sideways` を足す |
| 歩く・走る・滑る | `sprints straight toward the lens` / `plants one foot and slides, coat dragging behind` | ロック・疾走感のあるサビ・決意の歌詞に強い。相手は出さない |
| しゃがむ・跳ぶ | `crouches low like a pressed spring` → `bursts straight up toward the lens` → `hangs weightless` | 解放・サビ前・高揚感。顔が通り過ぎる所で1〜3コマ溶けたら `bake.py` で抜く |
| 座る | `sits the whole time in one plain dark leather armchair` / `leans elbows on knees` | 気だるい A メロ、内省、語りかけ。椅子は形と色を書く (背景と同明るさは避ける) |
| 寄りかかる | `leans against one plain dark wooden railing` / `pushes off upright` | 追憶・Bメロ・バラード・日常感 |
| 伏せる・寝転ぶ | `lies on side propped on one elbow, gazing upward` | 静かな間奏・夢・落ちサビなど、歌詞に必然性があるときだけ使う |
| 振り返る・見上げる | `looks back over one shoulder, chin tucked` | 挑発・問いかけ・余韻。背中を見せる長さを書く |
| リズム・ダンス | `a wave runs up through hips, ribs, shoulders, head last` → `stops dead in a sharp crooked pose` | ポップ・ダンス曲・リズムの強い所。ジャンルの固有名や舞台は書かず体の動きだけを書く |
| 物を持つ | `holds one electric guitar` / `holds one vintage microphone` / `holds one closed book` | **曲や歌詞に本当に合う物だけ1つ。** 形・色・持つ手を具体的に書く。不要なら使わない |

表にない姿勢も同じ書き方で作れる。「どこに体重が乗っているか」「一番手前に来る部位」「次の姿勢へどの順で動くか」の3つを書くだけ。

**遅れて動く物**: `hair and coat tails falling in long loops` / `scarf lagging behind and catching up`

**終わり**: `ending in a strongly tilted three-quarter close-up from slightly below, chin lifted, fierce gaze` のように、向き・傾き・高さ・表情を4つとも書く。

### 書き方の決まり

- 数字で時刻を書く: `0.0-0.9s:`。最後は `5.1s`。
- 動詞を強く: dives, whips, swoops, lunges, sweeps (静かな場面では glides, drifts, exhales, lifts slowly)。`moves` `turns` だけにしない。
- 左右は人物の右手・左手で書き、画面の左右は `to the left of the frame` と分ける。
- 大きさを言葉にする: `huge in the foreground`, `small at first and rapidly growing`, `filling most of the frame`。
- 画角は中央固定にせず、必要に応じて `off-center`, `entering from the side` などで変化を出す (合成側で左右へ寄せるのも有効)。
- 隠れることを書く: `the forearm passes close in front of the face, covering the mouth for a moment`。重なりが奥行きになる。
- 背景は決まり文に任せ、`move` では触れない。`chroma key` `deep space` と書くと、暗い緑・星・光の筋が出る。
- してほしくない動きは、短い否定に加えて、代わりの状態を書く: `Never turns away and never stretches both arms out sideways: elbows stay bent and face stays visible to the last frame.`
- 1本はカットなしの1続き。カットを入れるなら2つまで。
- 手: 開くのは1場面に片手だけ、しかも手前で大きく写るときだけ。両手を開いて遠くへ伸ばさない。両手は合わせず離す (触れると指が混ざる)。
- 歌う・話す場面では、口が長く隠れる動きにしない (2割まで)。

### 型

```
0.0-1.0s: <つかみ: 部位と大きさ、カメラの位置>.
1.0-2.4s: <Subject 1> <体: 肩→腰→頭の順、手前を通る物>, while the camera <反対向きの動き> to a <引きの大きさ>.
2.4-3.6s: [he/she/they] <逆側への動き>, <遅れて動く物>.
3.6-5.1s: the camera <寄り方> to a <傾き・向き・高さ> close-up of <部位>, <歌詞に合う表情>.
```

### 動きの骨組みの例

**動きはこの一覧に限らない。曲調・歌詞・人物に合わせて場面ごとに新しく作る。**

| 名前 | 骨組み | 効く理由・合う場面 |
|---|---|---|
| dive | 遠く→飛び込み→手が巨大→半周して背中 | 大きさの差が一番大きい。最後が顔でない |
| overhead | 真上の頭→顔が上を向く→腰の高さへ落ちて斜め | ほかの場面と高さも部位も違う |
| eye_to_sky | 片目→長い引き→腕が空へ→腕に沿って顔へ | 1つの長いカメラの動きで引きと寄りが両方入る |
| from_behind | 肩の後ろ→回って前へ→視線を向ける | 顔が出る瞬間が見せ場になる |
| fist_up | 拳→引いて沈む→突き上げ→顔 | ためがあるので解放が強い (ロック・決意) |
| hand_zoom | 目→引き→手へズーム→顔 | 寄る部位が3回変わる |
| dash | 遠くから走る→踏み止まって滑る→斜めの目 | 人とカメラが同時に近づく (疾走感) |
| pitch | 肩越し→投げる拳が画面いっぱい→引き→顔 | 投げる動きとカメラの後退が同時 |
| seated | 横向き座り→引いて全身→身を乗り出す→顔 | 体の線が斜めになり立ち姿と見分けがつく |
| jump | 真上からしゃがみ→顔が通り過ぎる→宙に浮く→落ちる | 高さが2度変わる (サビ前・跳躍) |
| railing | 手すりに腕を預ける→引いて全体→押し離して前へ | 日常感・追憶・語りかけ |
| wave | うなだれる→下から波→鋭く止まって決め | リズムのキレがはっきり出る |
| collar_burst | 襟を掴んで縮む→肩を開いて爆発→見上げ | 抑圧からの解放 |
| forearm_clear | 腕で目を隠す→振り払って見回す→正面を睨む | 迷い・葛藤からの決意 |

何本も撮って1本を選ぶのが普通。難しい動き (投げる、体を振る) は6〜9本、易しい動きは2〜4本が目安。

## 画面を組む

図形・空間背景 (`bg`) + 人物 (ふち・影・リム光・残像) + 3層奥行き (`fg_z`) + 太め/白抜き文字 + ポスト効果 (`bloom` / 色収差 / 周辺減光) で画面を構成する。バラードや静かな場面では `calm` / `dots` / `plain` と落ち着いた配色にし、ロックや疾走パートでは `z_tunnel` / `z_grid` / `hud_rings` / `embers_dark` 等でカメラリグ (`cam`) と拍同期の躍動感を作る。背景自体を `h3.ref2i` / `h3.fl2va` で描いたフル背景カット (`screen: "none"`) と織り交ぜてもよい。
画面は 1920x1080、48コマ/秒 (人物は24コマを滑らかに補間・倍速再生し、図形・カメラ・文字は毎フレーム 48コマで動く)。

### 並び (JSON) の項目

全体:

| 項目 | 中身 | 既定 |
|---|---|---|
| `scenes` | 場面の並び。上から順につながる | |
| `bpm` | 曲の速さ (早すぎる曲は半分テンポにしてよい)。図形・文字・`pump` の拍同期基準。曲が無ければ 120 | 120 |
| `audio` `audio_start` | 曲のファイルと、何秒から使うか | 無音 |
| `font` | 書体のファイル | PC にある太い日本語の書体 |
| `palette` | 色の名前を足す・変える `{"main":"#FF1254"}` | 下の表 |
| `cut_colors` | つなぎに使う色 | 黄・赤・水色 |
| `fx` | 全体ポスト効果 `{"bloom":0.22,"ca":2.5,"vignette":0.28,"grain":4}` (各省略可) | 弱め/無し |
| `deblush` | true で明るい肌色上の過剰な赤み (理由のない頬の赤らみ) を輝度を保って抑える | false |
| `jobs` | 同時に書き出す場面の数。1つで約1GBのメモリを使う | 4 |

場面ごと:

| 項目 | 中身 | 既定 |
|---|---|---|
| `clip` `len` | 動画か絵のファイル (`null` で文字・背景のみの画面)、使う長さ(秒) | |
| `speed` `from` | 再生の速さ、使い始めるコマ | 1、0 |
| `bg` | 背景 (下の表) | 生成り1色 |
| `shadow` `outline` | ずらした影の色、ふちの色。null で無し | 無し、白 |
| `scale` `x` `y` `rot` | 人物自体の大きさ、ずらし、傾き (`[開始, 終了]` で補間可) | 1.1、0、-10、0 |
| `anchor` | `"bottom"` で人物下端を画面下端に固定 (腰切り素材の浮き防止) | `"center"` |
| `cam` | 画面全体 (背景+人物+前景) を揺らす2Dカメラリグ `{"scale":[a,b],"x":[a,b],"y":[a,b],"rot":[a,b],"ease":"snap\|whip\|crash"}` | 固定 |
| `pump` `shake` | 拍同期のズーム脈動強度 (例 `0.03`) / カメラ微振動ピクセル (例 `4`) | 0、0 |
| `fg_z` | 人物の手前を通り抜けるZ軸パーティクル・速度線演出 (辞書または真偽値) | 無し |
| `tri_ghost` `rim_glow` | RGB 3色残像エコー / 人物輪郭の逆光リム光色 (`"red"` 等) | 無し |
| `grade` | 場面カラーグレーディング (`noir_red`, `heat_amber`, `cinema_cool`, `invert_eyes`) | 無し |
| `drift` | true で、ごくゆっくり流す。動きの少ない場面だけ | false |
| `tone` | 人物を2色にする `["ink","white"]` | 無し |
| `words` | 文字 (下) | 無し |
| `cut` | 前の場面からのつなぎ `iris` `bar` `slice` `glitch` `vortex` | そのまま切る |
| `screen` | 撮った背景の色 (`green` `blue` `none`=切り抜かない) | green |

`words` の1つ: `t` 文字 / `x` `y` 中心 / `h` 高さ / `color` `shadow` `stroke_color` `stroke_w` / `hollow` (白抜き文字) / `alpha` / `allow_overflow` (巨大文字の画面外はみ出し許可) / `rot` 傾き / `at` 出る時刻、`until` 消える時刻 (秒、場面の頭から。次の切り替わり前に消すときは明示) / `front` false で人物の後ろ / `vertical` true で縦書き / `anim` 出し方 (`pop` / `slam` / `slide` / `fade`) / `ease` (`z_in`, `z_out` 等)

背景 `bg`: `type` と、地の色 `color`、図形の色 `cols`

| type | 絵 | 合う場面 |
|---|---|---|
| `z_tunnel` `z_grid` | 奥から手前へ迫る3Dパース矩形トンネル / 床・天井グリッド | サビ、疾走、Z軸の奥行き強調 |
| `hud_diamond` `hud_rings` | 回転する菱形・照準HUD・幾何学二重リング | キメ、視線・焦燥・現代アニメ演出 |
| `noir_slash` `embers_dark` | 暗色斜線スラッシュ / 暗闇に舞う火の粉 | 葛藤、Bメロ、エモーショナル・夜系ロック |
| `rings` `rays` | 途切れた太い輪が回る (中心 `cx` `cy`) / 放射 | 大きく動く場面、クライマックス |
| `speed` `shards` `sparks` | 横線 / 飛び散る紙片 / 舞う火の粉 | 疾走、爆発、情熱 |
| `waves` `dots` `rows` | 波のしま / 網点 `dot` / 流れる言葉の行 `word` | うねり、文字主役、反復 |
| `calm` `plain` | 広がる丸 / 1色 | 静かな場面、バラード、余韻 |

### 色

| 名前 | RGB |
|---|---|
| cream 生成り | 248,243,231 |
| ink 墨 | 12,10,24 |
| blue 青 | 38,24,255 |
| red 赤 | 255,18,84 |
| cyan 水色 | 0,226,220 |
| yellow 黄 | 255,232,24 |
| orange 橙 | 255,98,32 |
| violet 紫 | 170,40,255 |
| white 白 | 255,255,255 |

(曲の世界観に合わせて `palette` でパステルやアースカラー等を足してよい)

- **人物の服と髪に少ない色を、地の色の軸に選ぶ。** 同じ色の地に置くと人物が沈む。
- 1場面は、地の色1 + 図形1〜3 + 影1 + 文字1〜2。続く場面で地の色を変える。
- 影は地の色と強く違う色 (青地に墨、生成りに水色、黄に赤)。**暗い服の人物で墨 (`ink`) の影を使うと、服と影がつながって見えるので、明るい色 (`cyan` `yellow` `red` `orange` `cream` 等) の影にする。**

### 人物と構図

- 影は右46・下26ドットまで、出だし1.3拍で開く。ふちは5ドット。
- **同じ画角・中央配置を続けない:** 毎場面キャラがど真ん中にいると退屈になりやすい。全身・膝上・座り等では左右へ大きくずらしたり、`cam` や `x` `y` `scale` `rot` に `[開始, 終了]` を入れてパン・傾きを付け、空いた余白に縦書き文字や `hollow` 巨大文字・図形の中心 (`cx` `cy`) を置く。
- **下端の断面を浮かさない (`anchor: "bottom"`) と頭切れ防止:** 腰上・膝上で撮った動画は縮小や上移動で下端の断面が宙に浮くため、引き・中景では `anchor: "bottom"` が有効。**ただしバストアップ等で顔が画面上端近くにある素材に `anchor: "bottom"` + 拡大をかけると上端方向へ頭・目がはみ出す**ため、アップ寄りの素材は `anchor: "center"`（`y` を `+20〜+45` に下げる）で両端を守る。
- **二重ズーム (`sc.scale * cam.scale`) に注意:** `scale` でキャラを拡大し、さらに `cam.scale` も `1.2` 以上にすると倍率が乗算されて頭頂や目元が画面上端からはみ出しやすい。ズーム演出は `sc.scale` か `cam.scale` の片方を主軸にし、合算倍率を設計時に確かめる。
- **キメの2色化 (`tone`) と `grade`**: 歌詞の叫びやサビの頭など強い瞬間は、0.5〜1.2秒の短いカットで `tone` や `grade` (`noir_red`, `invert_eyes`) を使うと強いコントラストが出る。
- **ずらしの限り:** 人物が画面の端で切れている側は、左右 (scale-1)×960、上下 (scale-1)×540 を超えてずらすと、切れた断面が見える。左右の端に触れていない引きのコマなら大きく横にずらしてよい。超えるなら scale を上げる。
- 人物に背景と同系色の小さな飾りがあり、抜けてしまう: 背景の色を変えて撮る。

### 文字

- 書体・傾き・出し方 (`anim`) は曲調に合わせる (ポップなら `pop`＋傾き強め、ロックなら `slam`／`slide`＋高コントラスト、バラードなら `fade`／細めや明朝系)。背景裏 (`front: false`) に大きな `hollow` (輪郭文字) や英語・曲名タイポを置くと画面の密度が上がる。
- 強い言葉を大きく、つなぎを小さく。位置は画面の上下に固定せず、人物と余白の関係に合わせて左右・縦書きも自由に使う。
- 時刻と先行出現: ゆっくりめの曲では拍基準のアニメ (`0.55拍`) や `alpha=0` からの `fade`/`slide` が原因で全編が0.2〜0.4秒遅く見えやすい。**アニメの入り時間を `min(0.22秒, 0.42拍)` 程度に詰め、`at`（および切り替わり `cut` の頭）も各フレーズ／各単語の歌唱開始より `0.12〜0.18秒` 手前に置く。** 連続歌唱中の単語切り替えも 0.025〜0.05秒単位の波形・クリック音声で全行実測し、**次カットへのワイプ (`cut`) が始まる前に `until` で確実に消す**。
- **暗色の文字 (`ink` 等) が暗い服・髪や暗い `z_grid` 上に重なると読めなくなるため、`shadow: "ink"` 付きの明るい文字色 (`cream`/`yellow`) にするか、余白へ逃がす。**
- 寄ったコマと引いたコマの両方で、目・口・手にかからないか見る。かかれば、文字のほうを動かす・小さくする・`until` で先に消す。

### つなぎ

0.25秒。輪が広がる `iris`、斜めの帯 `bar`、横ずれ `slice` に加え、サビや衝撃箇所では `glitch` や `vortex` も混ぜて使い、同じ物を3回続けない。引きの大きい空白多めのカットへ `iris` をかけると中身の人物が丸いシールのように浮くため、引きカットへの入りは直切りか `bar` / `glitch` を使う。静かなバラードでは無理に派手なつなぎを入れず、そのまま切るか控えめな `iris` にする。

### 送る用に小さくする

```
ffmpeg -i 完成.mp4 -vf scale=1280:720:flags=lanczos -c:v libx264 -preset medium -b:v 1060k -pass 1 -an -f null -
ffmpeg -i 完成.mp4 -vf scale=1280:720:flags=lanczos -c:v libx264 -preset medium -b:v 1060k -pass 2 -c:a aac -b:a 192k -movflags +faststart 送る用.mp4
```

3分で約29MB。

## 道具を作る

`shoot.py` と `cut.py` は下をそのまま写す。残りは表のとおりに作る。どれも、最初に短い動画で動くことを確かめてから使う。

| 道具 | すること |
|---|---|
| `shoot.py` | 台本から指示文を組み、撮る。`--dry` で指示文だけ見る |
| `cut.py` | 1色の背景を抜く。`compose.py` から使う |
| `contact.py 動画 出力.png 始め 終わり 間隔 列数 [--box x,y,幅,高さ]` | コマを一覧に並べ、左上に番号を入れる。横幅は1コマ440。`--box` で一部だけ拡大 |
| `bake.py 入力 出力 '{"bad":[…],"map":[…]}'` | `bad` のコマを捨て、その前後7コマを含む区間へ、残った良いコマを等間隔に並べ直す (同じコマが続いて止まって見えるのを防ぐ)。`map` は [出る位置 0〜1, 元のコマ] の折れ線で緩急を付ける。124コマ・24コマ/秒、`-crf 10 -pix_fmt yuv444p` で書き出す。第3引数は JSON ファイルパスも受け取れると Windows で扱いやすい |
| `compose.py 並び.json 出力 [still 場面番号 秒…]` | 「画面を組む」の項目を読んで1本にする。下の順で重ねる (`still` のときは指定秒のコマだけを描画すると高速) |
| `check.py 完成.mp4 [前の版] [--audio 曲]` | 点滅・黒画面・止まり・音のずれ・前の版と違う秒を調べる |

`compose.py` の1コマの重ね順:

1. 背景の地の色 → 図形 (`z_tunnel`/`z_grid`/`hud_*` 等含む) → `front` が false の文字 (後ろ文字・`hollow`)
2. 動画は 1920x1080 へ lanczos で広げてから切り抜く。`anchor` (`"bottom"` または `"center"`) を基準に `scale` `x` `y` `rot`、さらに `grade` (`noir_red` 等) をかける
3. 残像・発光・影・ふち: `tri_ghost` → ずらした影 → 太らせたふち → `rim_glow`
4. 人物 → 前景Z軸演出 (`fg_z`) → 残りの文字 (影は右下へ14ドット)
5. 画面全体のカメラリグ (`cam`・`pump`・`shake`) → ポスト効果 `fx` (1/4解像度 `bloom`・色収差 `ca`・周辺減光 `vignette`・フィルムグレイン `grain`)

動きの式 (t は 0→1): 図形と影は `1-(1-t)^4` で速く入って止まる。文字の大きさは0.55拍で `(t-1)^2*((s+1)*(t-1)+s)+1` (s=1.9)、少し行き過ぎて戻る。`cam` は `snap` / `whip` / `crash`、文字は `z_in` / `z_out` 等の加減速も指定できる。
書き出しは `-crf 15 -pix_fmt yuv420p`、色は bt709。

`check.py` の測り方:

- 点滅: 64x36 に縮めた明るさの平均が、0.05 以上の幅で上下に向きを変えた回数を1秒の窓で数える。2回で1往復。
- 黒画面・止まり: FFmpeg の `blackdetect=d=0.1` と `freezedetect=n=-60dB:d=0.5`。
- 音のずれ: 曲と完成品の、頭・中ほど・終わりの5秒ずつの相互相関。
- 前の版との違い: 96x54 に縮め、コマごとの差の平均が 0.5 (0〜255 のうち) を超える秒。

### shoot.py

指示文の決まり文が入っている。質を大きく左右するので、言葉を変えない。

```python
import json,os,time,uuid,mimetypes,urllib.request,urllib.error
from pathlib import Path
B=os.environ.get("H3_URL","http://127.0.0.1:8700"); WAIT=("queued","running","waiting","pending","preparing")
SCREEN={"green":("vivid light green","#3CF028"),"blue":("vivid pure blue","#2848F0")}
def req(m,p,body=None,ct="application/json"):
    try: return json.load(urllib.request.urlopen(urllib.request.Request(B+p,method=m,data=body,headers={"Content-Type":ct} if body else {}),timeout=120))
    except urllib.error.HTTPError as e: raise SystemExit(f"{e.code} {e.read().decode('utf-8','replace')[:600]}")
    except urllib.error.URLError as e: raise SystemExit(f"{B} につながらない ({e.reason})。studio を起動するか、H3_URL を直す")
def upload(p):
    p=Path(p); bd=uuid.uuid4().hex; h=f'--{bd}\r\nContent-Disposition: form-data; name="files"; filename="{p.name}"\r\nContent-Type: {mimetypes.guess_type(p.name)[0]}\r\n\r\n'
    r=req("POST","/api/uploads",h.encode("utf-8")+p.read_bytes()+f"\r\n--{bd}--\r\n".encode(),f"multipart/form-data; boundary={bd}"); return (r[0] if isinstance(r,list) else r["items"][0])["id"]
def submit(tab,kind,params): return req("POST","/api/jobs",json.dumps({"tab":tab,"kind":kind,"params":params}).encode())["id"]
def fetch(j,out):
    """出来るまで待って保存する。失敗なら理由を返す"""
    while (q:=req("GET",f"/api/jobs/{j}"))["status"] in WAIT: time.sleep(2)
    g=[x for x in req("GET","/api/gallery?limit=80") if x.get("job_id")==j]
    if not g: return str(q.get("error") or q["status"])[:300]
    u=g[0]["url"]; Path(out).write_bytes(urllib.request.urlopen(u if u.startswith("http") else B+u,timeout=120).read())
import sys,subprocess
F,FPS=124,24
STYLE="High-budget theatrical Japanese anime sakuga (MAPPA/Ufotable/TRIGGER crisp modern aesthetic), razor-sharp varied lineweight, rich multi-tone cel shading with crisp rim highlights."
LOOK=("{style} "
"{He} moves as a solid three-dimensional body with real depth, never like a flat cut-out: arms, shoulders and head travel toward and away from the camera, growing and shrinking in perspective and overlapping one another; ribcage and hips twist against each other; {his} head constantly changes its angle, turning, tilting and nodding, so that the face is redrawn from a new angle on every drawing. Movement starts in the hips and shoulders and reaches elbows, wrists, head and hair one after another along curved arcs, then overshoots and settles. Every key pose has a clear silhouette and strong foreshortening, with clean headroom above hair crown in knee-up and waist-up shots. {trail} drag behind the body. The camera is an actor too: it rushes in, flies back, swoops around {him} and zooms onto the part that matters, always accelerating and braking smoothly, never at constant speed, so that {his} size in the frame changes dramatically. "
"The background is <Subject 2>, one flat sheet of {paper} paper, exactly the same bright saturated color ({hx}) as in <Picture 1>, evenly lit, from edge to edge in every frame: darkless, shadowless, no gradient, no floor, no horizon, no shapes, no sparkles, no particles, no speed lines; it is a paper sheet, not a place. No text, letters, logos or watermarks. ")
SLOW="The whole shot is filmed in smooth high-frame-rate slow motion, every drawing sharp and clean, with no motion blur and no smearing. "
def prompt(D,n):
    s=D["scenes"][n]; he,him,his=D.get("pronouns",["they","them","their"]); who=D.get("noun","character"); paper,hx=SCREEN[D.get("screen","green")]; is_="have" if he=="they" else "has"; sing=bool(s.get("sing")); fist=s.get("fist")
    return ("subject_definitions:\n<Subject 1> is the single lone character whose appearance comes from <Picture 1> (one character design sheet: the same "+who+" from the front and from the back) and <Picture 2> (high-detail theatrical anime face close-up): "+D["who"]+".\n<Subject 2> is the plain "+paper+" paper backdrop of <Picture 1> and <Picture 2>.\n"+("<Audio 1> is the supplied isolated vocal for the entire clip and is reused as the synchronized voice of <Subject 1> (S1).\n" if sing else "")+
    "\nsummary:\n"+("[reference generation + audio reuse]" if sing else "[reference generation]")+" One continuous shot with no cut of one lone <Subject 1> alone in the frame in explosive full-body motion, seen from a camera that dramatically rushes in and pulls away, "+("singing <Audio 1> with clearly synchronized lip movement.\n" if sing else "without singing.\n")+
    "\nretention_analysis:\n<Subject 1>: fully_preserved - "+D["keep"]+" are kept exactly from every angle.\n<Subject 2>: fully_preserved - the same flat "+paper+" fills the whole background from the first frame to the last.\n"+("<Audio 1>: fully_copy - <Audio 1> is reused 1:1 as the complete synchronized audio track.\n" if sing else "")+
    "\ndetailed_description:\n"+LOOK.format(trail=D["trail"],style=D.get("style",STYLE),He=("The character" if he=="they" else he.capitalize()),his=his,him=him,paper=paper,hx=hx)+"\n[Shot 1] "+SLOW+(D["fist"].rstrip()+" " if fist else "")+s["move"].rstrip()+" "+("<Subject 1> (S1) sings the supplied vocal: "+his+" small, neatly drawn anime mouth opens and closes in precise time with every syllable of <Audio 1>, closing in the pauses. " if sing else his.capitalize()+" mouth does not sing or speak. ")+
    ("" if fist else "Each hand always has exactly one thumb and four fingers. ")+he.capitalize()+" "+is_+" exactly two arms. Only one lone "+who+" occupies the scene from start to finish.\n\noverall_soundscape:\n"+("Only the vocal of <Audio 1>; no other voices or effects.\n" if sing else "Quiet ambience only.\n")+"\nnon_diegetic_music:\nN/A")
def main():
    A=[a for a in sys.argv[1:] if a!="--dry"]; f=Path(A[0]).resolve(); D=json.loads(f.read_text(encoding="utf8")); R=f.parent; N=A[2:]
    if "--dry" in sys.argv: [print(prompt(D,n)) for n in N]; return
    T=R/"takes"; T.mkdir(exist_ok=True); refs=[upload(R/D["sheet"]),upload(R/D["face"])]; J=[]
    for s in map(int,A[1].split(",")):
        for n in N:
            c=D["scenes"][n]; ids=list(refs); par={"prompt":prompt(D,n),"width":1088,"height":608,"seed":s,"style":"none"}
            if c.get("sing"):                                       # 歌を speed 倍に引き伸ばして渡す。同じ倍率で速く再生すると口が合う
                q=T/f"voice_{n}.wav"; v=c["speed"]; L=F/FPS
                subprocess.run(["ffmpeg","-nostdin","-v","error","-y","-i",str(R/D["voice"]),"-af",f"atrim=start={c['start']},asetpts=PTS-STARTPTS,atrim=end={L/v+.2},rubberband=tempo={1/v:.5f}:formant=preserved:pitchq=quality,apad,atrim=end={L}","-ac","1","-ar","48000",str(q)],check=True); ids.append(upload(q)); par.update(seconds=0,vocal_lock=True)
            else: par["seconds"]=round(F/FPS,3)
            par["references"]=ids; J.append((n,s,submit("video","h3.ref2va",par)))
    print(len(J),"本を入れた。終わりはおよそ",time.strftime("%H:%M",time.localtime(time.time()+115*len(J))),"(ほかの待ちがなければ)",flush=True)
    for n,s,j in J: e=fetch(j,T/f"{n}_{s}.mp4"); print(time.strftime("%H:%M:%S"),n,s,"失敗 "+e if e else "できた",flush=True)
if __name__=="__main__": main()
```

### cut.py

```python
import cv2, numpy as np
def strength(f, screen):                       # 背景の色の強さ。f は RGB
    f = cv2.GaussianBlur(f.astype(np.float32), (0, 0), 1.)
    a, b = (1, 2) if screen == "green" else (2, 1)
    return f[..., a] - np.maximum(f[..., 0], f[..., b])
def measure(frames, screen="green"):           # 動画の中の9コマほどを渡し、1度だけ測る。大アップで背景が見えないコマがあるので、コマごとに測らない
    e = [np.concatenate([d[:30].ravel(), d[:, :30].ravel(), d[:, -30:].ravel()]) for d in (strength(f, screen) for f in frames)]
    return max(90., max(np.percentile(x, 85) for x in e))
def cut(rgb, ref, screen="green"):             # 返り値: 色かぶりを除いた色、不透明度 0-255
    q = cv2.bilateralFilter(np.ascontiguousarray(rgb), 5, 14, 3)
    q = cv2.addWeighted(q, 1.7, cv2.GaussianBlur(q, (0, 0), 1.7), -.7, 0)       # 拡大した線を締める
    a = 1 - np.clip((strength(q, screen) / ref - .10) / .38, 0, 1); a = a * a * (3 - 2 * a)
    k, o = (1, 2) if screen == "green" else (2, 1)
    c = q.copy(); c[..., k] = np.minimum(q[..., k], np.maximum(q[..., 0], q[..., o]))
    a = (a * 255).astype(np.uint8); n, lab, st, _ = cv2.connectedComponentsWithStats((a > 40).astype(np.uint8))
    if n > 1:                                  # 人物から離れた小さなごみを消す
        ok = np.r_[False, st[1:, 4] >= max(60, st[1:, 4].max() * .0012)][lab].astype(np.uint8)
        a = np.where(cv2.dilate(ok, np.ones((7, 7), np.uint8)) > 0, a, 0).astype(np.uint8)
    return c, a
```

## API

ほかの生成の仕組みに替えるときは、`shoot.py` の送り方の所だけ直す。

- 素材を送る: `POST /api/uploads` (multipart、`files`) → `id`
- 頼む: `POST /api/jobs` `{"tab":"video","kind":"h3.ref2va","params":{prompt,width,height,seed,style:"none",references:[id…],seconds}}`
- 歌わせる・話させる: `references` の最後に声を足し、`seconds:0`、`vocal_lock:true`
- 状態: `GET /api/jobs/<id>`。取り消し: `POST /api/jobs/<id>/cancel` (自分が入れた物だけ)
- 出来た物: `GET /api/gallery?limit=80` の `job_id` が同じ物の `url`
- 静止画参照生成 (`face_pro` やキービジュアル作成): `"tab":"image","kind":"h3.ref2i"`
- 静止画からの動画化 (目・楽器のキメカット等): `"tab":"video","kind":"h3.fl2va"`
- 静止画編集: `"tab":"image","kind":"h3image.edit"`

指示文の中では `<Picture 1>` `<Audio 1>` のように、送った順で指す。

## 部品だけ直す

1. 一番きれいに写るコマから部品を正方形に切り出し、1024x1024 に広げる。
2. `h3image.edit` に、切り出した絵と設定画を渡して描き直す。「直すのはここだけ、ほかは全部そのまま」と、直した後の形を具体的に書く。4種ほど作って選ぶ。
3. 貼る範囲を多角形で決める。古い形が全部隠れる広さにし、線の外側で切る。
4. 全コマへ貼る。基準のコマの特徴点 (`goodFeaturesToTrack`) を、貼る範囲のまわりから取り、前後のコマへ `calcOpticalFlowPyrLK` で追い、`estimateAffinePartial2D` で位置・大きさ・回転を出す。毎回、基準のコマと見比べる (前のコマからの足し算だと、ずれがたまる)。4倍の細かさで貼って縮め、ふちを1.5画素ぼかす。追えた割合が低いコマは拡大して見る (0.35 くらいでも、目で見て合っていればよい)。
5. **部品と、その後ろの髪が別々に動くときは2回に分ける。** 1回だと後ろの髪の線が段になる。
   - 1回目: 描き直しの絵から部品を消した絵 (`cv2.inpaint`) を使い、追う範囲を髪だけにして、古い部品が見えていた所へ髪を貼る。ぼかし 2.5。
   - 2回目: 部品だけを細く切り抜いた形で、追う範囲を、部品が付いている所 (顔など) にして貼る。ぼかし 0.7。
6. 描き直した絵は色が少し変わる。元の同じ部品と平均の色を比べて合わせてから貼る。
7. **体のつながりの間違い (腕の付け根が襟の後ろから出ている、など) は、言葉で頼んでも元の絵のまま返ってくる。** 正しい形の下絵を自分で描いてから仕上げさせる。
   - 切り出した絵の上に、肩・袖・脇のなめらかな輪郭を布の色で平らに塗り、ふちの線と折り目を数本引く。古い部品が見えていた所は背景色で消す。
   - 指示文は「平らな所だけに影と折り目を足す。輪郭と線の位置は変えない」。下絵の継ぎ目や背景色の四角が残ると、それも物として描かれるので、周りの色に合わせる。
   - 腕と胴を別々に追って差を見る。1画素未満なら1回で貼ってよい。

小さく写る同じ人物の部品も、同じ描き直しの絵を縮めて使える。

## 守ること

- 使う絵・曲・書体の権利と、生成モデルの利用条件を確かめる。人のキャラクターは、許可された範囲で使う。
- 性的な見た目の人物・構図は作らない。
- ダウンロード、公開、投稿は、頼んだ人の了解を得てから。
- 渡された曲は無加工で使う。
- 良いと言われた場面は、直してと言われた所のほかは変えない。
