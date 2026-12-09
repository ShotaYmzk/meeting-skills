# meeting-skills

研究室の進捗ミーティング用の Claude スキル2つ。

| スキル | やること |
|---|---|
| `meeting-transcript-formatter` | Whisper などで作った雑な文字起こしを、話者分離・誤変換修正・フィラー除去した整形版と、議題別まとめ（先生の指摘・決定事項・TODO表）にする |
| `meeting-task-prompt-generator` | 確認済みの議事録を Notion のデータベースに登録し、TODO を棚卸しして、Claude Code の `/goal` に貼れる実行プロンプト1本にまとめる |

使う順番: 録音 → 文字起こし → **formatter** で議事録にする → 自分で確認・修正 → **task-prompt-generator** で Notion 登録とプロンプト作成 → Claude Code に貼って実行。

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

## 使う前に自分用に書き換えるところ

`＜＞` で囲んだ部分が書き換える場所。

- `meeting-transcript-formatter/SKILL.md` の「前提」: 研究テーマとキーワード（話者ラベルを自分の名前にしたければそこも）
- `meeting-transcript-formatter/references/terms.md`: 専門用語の誤変換辞書（今は麻雀AI研究の例が入っている）
- `meeting-task-prompt-generator/references/notion-db.md`: 自分の Notion データベースの URL とデータソースID。データベースは「名前（タイトル）・日付（日付）・備考（テキスト）」の3列で作っておく
- `meeting-task-prompt-generator/references/project-constraints.md`: 研究上の制約、計算機、レポートの置き場所

Notion を使わない場合は、task-prompt-generator を呼ぶときに「Notionには登録しないで」と言えば、プロンプト作成だけ行う。
