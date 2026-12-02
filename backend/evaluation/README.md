# Evaluating the pronunciation check

This measures how well the system agrees with a human expert. Each recording goes through
the same steps as the app (recording checks, wav2vec2 phoneme recognition, assessment), and the
result is compared with what the expert heard. Nothing is saved to the database.

## 1. Before you start

- Verify the reference words with a Malay linguist or phonetician and mark them `verified`.
  Unverified words still run, but the summary warns about them, because a wrong reference makes
  every result for that word wrong.
- `PHONEME_RECOGNIZER=wav2vec2-espeak` must be set in `backend/.env`, and MongoDB must be running.
- Get consent from every speaker you record.

## 2. Collect recordings

Put all audio files in one folder (`.wav`, `.mp3`, `.m4a`, `.webm`, `.ogg`, `.flac`, `.aac`).
Name them `<word>_<speaker>.wav`, e.g. `ramai_s01.wav`, so the template can fill in the word.

Suggested groups:

| group     | who                                   | tests                                 |
|-----------|---------------------------------------|---------------------------------------|
| `native`  | Native Malay speakers                 | false alarms (correct speech marked wrong) |
| `learner` | Non-Malay students (the target users) | whether real mistakes are caught      |

## 3. Create and fill in `labels.csv`

From the `backend` folder, with the venv active:

```bash
python -m evaluation.evaluate --make-template D:\path\to\recordings
```

Open `labels.csv` in Excel and fill in each row:

| column       | what to write                                                       | example        |
|--------------|---------------------------------------------------------------------|----------------|
| `file`       | audio file name (already filled)                                    | `ramai_s01.wav`|
| `word`       | the word the speaker was asked to say (check it)                    | `ramai`        |
| `speaker_id` | anonymous speaker code                                              | `s01`          |
| `group`      | `native` or `learner`                                               | `learner`      |
| `expert_ipa` | what the expert **actually heard**, same format as the references   | `[la+mai]`     |
| `notes`      | anything useful (optional)                                          | `noisy room`   |

`expert_ipa` is the answer key. Write the sounds that were produced, not the correct ones: if the
speaker said "lamai" for "ramai", write `[la+mai]`. Rows with an empty `expert_ipa` are skipped.
Save as CSV UTF-8 so IPA symbols are kept.

## 4. Run

```bash
python -m evaluation.evaluate D:\path\to\recordings
```

Results go to `<folder>\results\`:

- `summary.csv` - all measures, overall (`all`) and per group
- `recordings.csv` - one row per recording: reference, expert and model phonemes, both verdicts, agreement
- `target_sounds.csv` - one row per /r/, /ɲ/, /ŋ/ in each word: expert vs system

## 5. What the measures mean

"Positive" means *mispronounced*. TP = mistake caught, FP = false alarm, FN = missed mistake,
TN = correct pronunciation accepted.

| measure | meaning |
|---|---|
| inconclusive rate | How often the system said "unclear" instead of giving a verdict. Those recordings are left out of the measures below and counted separately. |
| phoneme error rate (PER) | Differences between model phonemes and expert phonemes, divided by the expert's phoneme count. Lower is better. |
| word verdict agreement | How often the correct/incorrect verdict matches the expert's. |
| kappa | Agreement corrected for chance (Cohen's kappa): <0.2 slight, 0.2-0.4 fair, 0.4-0.6 moderate, 0.6-0.8 substantial, >0.8 almost perfect. |
| precision | When the system says "wrong", how often the expert agrees. Low precision means students are unfairly marked wrong. |
| recall | Of the mistakes the expert heard, how many the system caught. |
| /r/, /ɲ/, /ŋ/ | The same measures for each target sound. |

The expert's word verdict is "correct" only when every sound matches the reference.

Report the numbers with the number of recordings and speakers, for example:
"On 300 recordings from 10 speakers, agreement with the expert on /r/ was X% (kappa Y)."
