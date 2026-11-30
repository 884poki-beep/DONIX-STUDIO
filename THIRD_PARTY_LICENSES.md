# DONIX STUDIO — Third-party notices / 第三者素材

対象: v1.5.0。ビルド設定に基づく一覧。各配布元の現行規約と配布物に付属する原文が優先されます。

## 内蔵音源（APKに同梱）
- GeneralUser GS — S. Christian Collins、独自ライセンス。音楽制作・ソフトウェア利用を認める一方、一部サンプルの出所に不確実性がある旨を明記。ビルドで取得する GeneralUser-GS-LICENSE.txt が原文。商用アプリ化前に再検討。
  https://github.com/mrbumpy409/GeneralUser-GS/blob/main/documentation/LICENSE.txt
- FreePats FSBS Electric Guitar Clean #1 / Jazz — CC0 1.0。2026-08-07 配布版。
  https://freepats.zenvoid.org/ElectricGuitar/clean-electric-guitar.html
- Spanish Classical Guitar — Roberto / FreePats、CC0 1.0、2019-06-18。
  https://freepats.zenvoid.org/Guitar/acoustic-guitar.html
- Upright Piano KW — Gonzalo and Roberto / FreePats、CC0 1.0。
- YDP Grand Piano — Zenph Studios Yamaha Disklavier Pro Piano Multisamples、Dr. Mikhail Krishtal and team for OLPC、Roberto / FreePats によるSoundFont、CC BY 3.0。
  https://freepats.zenvoid.org/Piano/acoustic-grand-piano.html
- Bass Guitar YR (Yamaha RBX) — Andrea Biasior / FreePats、CC0 1.0。
  https://freepats.zenvoid.org/ElectricGuitar/clean-electric-bass.html
- AVL Drumkits 1.1 Black Pearl / Red Zeppelin — Glen MacArthur、CC BY-SA 3.0、非サンプルライブラリ作品について作者の例外あり。SF2は変更せず同梱。
  https://bandshed.net/pdf/AVL-Drumkits%20CC-BY-SA%20License.pdf
- VSCO 2 Community Edition — Versilian Studios LLC、Sam Gossner、Simon Dalzell and contributors、CC0 1.0。32kHz mono SF2、ループ等に加工。
  https://github.com/sgossner/VSCO-2-CE
- Japanese-Voice.json — HTS Voice NIT ATR503 M001 v1.05、HTS Working Group、Nagoya Institute of Technology / Tokyo Institute of Technology、CC BY 3.0。Open JTalkで生成後、切り出し・解析・音程適応。Japanese-Voice-LICENSE.txt に詳細。
  https://open-jtalk.sourceforge.net/readme_hts_voice_nitech_jp_atr503_m001.php

ライセンス原文:
CC0 1.0 https://creativecommons.org/publicdomain/zero/1.0/legalcode
CC BY 3.0 https://creativecommons.org/licenses/by/3.0/legalcode
CC BY-SA 3.0 https://creativecommons.org/licenses/by-sa/3.0/legalcode

## ソフトウェア
- WORLD (Masanori Morise), 修正BSDライセンス。録音音声のF0・スペクトル包絡・非周期性分析と合成。固定リビジョン c794856b537758a3d300757db2e5e31685a822c2 をビルド時に取得し、Android NDKでネイティブライブラリにコンパイル。原文 WORLD-LICENSE.txt をAPKに同梱。利用者の音源は同梱せず、端末内で処理。 https://github.com/mmorise/World
- Android SDK / WebView、Web Audio API、IndexedDB、DecompressionStream はプラットフォーム機能。UTAU/SF2読み込み・歌声生成はアプリ内のJavaScript実装。現行Gradle構成に追加Javaランタイム依存なし。ネイティブWORLDは下記の通り別途同梱。
- ビルド専用: Gradle、Android Gradle Plugin、JDK、GitHub Actions、Open JTalk、HTS engine/辞書、NumPy、FFmpeg、7-Zip等。これらの実行ファイルをAPKに同梱する構成ではない。ビルド環境側には各ツールのライセンスが適用される。生成音源の権利条件は上記参照。
- 依存関係チェックは新規のAndroidランタイム依存を検出する保守用チェックであり、完全なライセンス監査ではない。

## 利用者が取り込む音源
UTAU音源、外部SF2、録音やサンプルは同梱音源とは別扱い。登録者は各配布元の利用規約・許諾・クレジットを確認してください。重音テト等の音源は同梱していません。音源や加工素材の再配布は配布元の許諾を確認してください。生成音声・プロジェクトの共有も各規約に従ってください。
