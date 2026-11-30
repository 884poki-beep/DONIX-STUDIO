# DONIX STUDIO — Android DAW 試作版

## 機能
- 最大16トラック（MIDI風シーケンサー、ドラム、オーディオ）
- 1〜128小節、40〜240 BPM。16分音符の打ち込み、オクターブ切替、小節複製。
- 簡易合成音色4種（ピアノ風・ベース・シンセ・オルガン）と合成ドラム6種。
- 音声取り込み、波形、開始位置・切り出し・長さの数値編集、分割、複製。
- マイク録音（WebViewの録音機能と端末のマイク権限が必要）。
- 音量、左右PAN、ミュート、ソロ。再生、停止、ループ、メトロノーム。
- .donix形式の保存・読み込み（音源も同梱）、ステレオWAV 44.1kHz/16bit書き出し。
- アカウント・通信なし。Android 8.0以降を対象。縦横画面対応。

## GitHubからAPKを作る
1. GitHubで新規リポジトリ `DONIX-STUDIO` を作成（privateでも可）。
2. ZIPを展開し、展開された中身をリポジトリのルートへ配置。`app`、`settings.gradle`、`build.gradle`、`gradle.properties`、`.github/workflows/build.yml` が同じルート構造になるようにする。`.github` は隠しフォルダなので注意。
3. **最初のビルド前に署名鍵を登録することを推奨**。同じ鍵でビルドしないとAndroidが上書き更新を拒否する場合がある。別添の鍵テキストがある場合は全文をコピーし、Settings → Secrets and variables → Actions → New repository secret、Nameを `DONIX_KEYSTORE`、Secretに全文を貼る。鍵はリポジトリのファイルにアップロードしない。安全な場所に保管する。
4. Actions → Build DONIX STUDIO APK → Run workflow。初回のmainへのpushでも自動実行。
5. 成功後、Releases → v0.1.0 → Assets → `DONIX-STUDIO.apk` をダウンロード。ActionsのArtifactにも `app-debug.apk` がある。
6. 端末でインストール。不明なアプリのインストール許可が必要な場合がある。

## ローカルビルド
JDK 17、Gradle 8.9、Android SDK 35とBuild Tools 35.0.0を用意し、ルートで `gradle :app:assembleDebug`。Android Studioでもプロジェクトを開ける。出力は `app/build/outputs/apk/debug/app-debug.apk`。

## ブラウザで試す
`app/src/main/assets/index.html` をPCブラウザで開く。ローカルファイルの読み込み・保存・マイク使用はブラウザの設定に依存する。マイクが利用できない場合は localhost のWebサーバー上で開くかAndroid版で試す。

## 確認結果・制約
- Chromiumのテストページ上でMIDI/ドラム入力、WAV取り込み、再生状態、ミキサー表示、WAVバイナリ生成（非無音・2ch・44.1kHz）、プロジェクトデータ生成と読み込みを確認。保存ファイルの受け渡しはテスト用コールバックで確認し、実際のブラウザのダウンロード機能とマイクは未検証。
- Android SDKが利用できない環境で作成したため、APKビルド、Android実機の動作・録音・保存先の選択は未検証。
- 簡易音源はサンプルベースのリアルな楽器音源ではない。MIDIファイル入出力、リアルタイム鍵盤録音、ピッチ補正、EQ/リバーブなど個別エフェクト、MP3書き出し、背景再生、自動遅延補正は未実装。
- 音声デコード形式はWebView依存。まずWAVを推奨。テンポ変更で音声クリップの伸縮はしない。
- 音声取り込みは1ファイル80MB、プロジェクト読み込みは220MBまで。書き出しは10分まで。大容量データはメモリ不足の可能性がある。
- 自動保存なし。アプリを閉じる前にプロジェクトを保存すること。

## 著作権・ライセンス（v1.4.10）
- [第三者素材一覧](THIRD_PARTY_LICENSES.md) / [利用条件案](USAGE-DRAFT.txt)。本体ライセンスの新規付与ではありません。
- 設定 → 著作権・ライセンス情報。UTAU音源の権利情報登録、楽曲クレジットのTXT書き出しに対応。自動一覧は確認用で、全ての音源利用を追跡するものではありません。
- CIで新しいAndroidランタイム依存とAPK内の通知ファイルを確認します。完全なライセンス監査ではありません。
