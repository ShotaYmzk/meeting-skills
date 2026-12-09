# meeting-skills

研究室の進捗ミーティング用の Claude スキル2つ。

| スキル | やること |
|---|---|
| `meeting-transcript-formatter` | 録音ファイルを Whisper（large-v3）で文字起こしし、または Whisper などで作った雑な文字起こしを受け取って、話者分離・誤変換修正・フィラー除去した整形版と、議題別まとめ（先生の指摘・決定事項・TODO表）にする |
| `meeting-task-prompt-generator` | 確認済みの議事録を Notion のデータベースに登録し、TODO を棚卸しして、Claude Code の `/goal` に貼れる実行プロンプト1本にまとめる |

使う順番: 録音 → **formatter** に音声ファイルを渡す（Whisper での文字起こしも自動）→ 議事録になる → 自分で確認・修正 → **task-prompt-generator** で Notion 登録とプロンプト作成 → Claude Code に貼って実行。

## 入れ方

### Claude Code
```bash
git clone https://github.com/ShotaYmzk/meeting-skills.git
```
```bash
cp -R meeting-skills/meeting-transcript-formatter meeting-skills/meeting-task-prompt-generator ~/.claude/skills/
```

### claude.ai（Web / アプリ）
各フォルダを zip にして、設定 → Capabilities（機能）→ Skills からアップロードする。

## Whisper（文字起こし）について

録音ファイル（m4a / mp3 / wav / mp4 など）を渡すと、formatter が環境に合わせて Whisper を入れて文字起こしする。

- Apple Silicon の Mac: mlx-whisper（arm64 版の Python が必要）
- NVIDIA GPU: faster-whisper（CUDA）
- それ以外: faster-whisper（CPU。遅い）

モデルは精度優先で `large-v3`（初回に約3GBダウンロード）。手で動かす手順は
`meeting-transcript-formatter/references/whisper.md`、スクリプトは `meeting-transcript-formatter/scripts/transcribe.py`。
claude.ai の Web 版ではダウンロードできないことがあるので、そのときは自分の PC で文字起こしして結果を貼る。

## 使う前に自分用に書き換えるところ

`＜＞` で囲んだ部分が書き換える場所。

- `meeting-transcript-formatter/SKILL.md` の「前提」: 研究テーマとキーワード（話者ラベルを自分の名前にしたければそこも）
- `meeting-transcript-formatter/references/terms.md`: 専門用語の誤変換辞書（今は麻雀AI研究の例が入っている）
- `meeting-task-prompt-generator/references/notion-db.md`: 自分の Notion データベースの URL とデータソースID。データベースは「名前（タイトル）・日付（日付）・備考（テキスト）」の3列で作っておく
- `meeting-task-prompt-generator/references/project-constraints.md`: 研究上の制約、計算機、レポートの置き場所

Notion を使わない場合は、task-prompt-generator を呼ぶときに「Notionには登録しないで」と言えば、プロンプト作成だけ行う。
