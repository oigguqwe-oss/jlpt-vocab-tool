# jlpt-vocab-tool

一次推播一個日檢（JLPT）單字的學習工具，附不卡進度的複習佇列。
A one-word-at-a-time JLPT vocabulary push tool with a non-blocking
spaced-review queue.

## 為什麼做這個

背單字最怕卡在同一個字。這個工具的規則來自實際每日使用：

- 一次只推一個單字，回答「背起來了／還沒背起來／跳過」就往下走
- 沒背好的字約 45 分鐘後穿插複習，不阻擋新單字
- 背過與跳過的字不會再以新字出現
- 進度存成 JSON，隨時可查、可備份

## 安裝與使用

需要 Python 3.10+，無第三方相依。

```bash
# 從你自己的 Anki 牌組匯入（.apkg -> words.json）
python -m jlpt_vocab.cli import-apkg my-deck.apkg --out words.json

# 或準備你自己的單字檔（CSV 或 JSON，格式見 examples/words.csv）
python -m jlpt_vocab.cli --words examples/words.csv next
python -m jlpt_vocab.cli --words examples/words.csv answer mastered
python -m jlpt_vocab.cli --words examples/words.csv stats
```

單字檔欄位：`id, kanji, kana, meaning, level, example, example_translation`
（只有 kanji / kana / meaning 必填）。本專案不內建任何第三方牌組資料，
請使用你自己有權使用的單字清單（例如從自己的 Anki 牌組匯出）。

## 開發

```bash
python -m pytest tests/
```

## Roadmap

- [x] Anki .apkg 直接匯入
- [ ] 例句難字自動標振假名
- [ ] TTS 語音推播
- [ ] Telegram / LINE 推播整合

## License

MIT
