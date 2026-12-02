# ScramblyChain

ScramblyChain is a word-chain fighting game for NLP Lab 2.2. Roll for tiles or a card, then spell a word that starts with the last letter in the chain. Each letter deals one damage. Unused tiles and cards carry over, and you get five hints per match.

## Play

Use Python 3.11 or newer. Start the browser game from the project folder.

```sh
python3 chain_ko_web.py
```

Open [the local arena](http://127.0.0.1:8765/) and choose **Start fight**. For terminal play, run `python3 chain_ko.py`.

For live model play, set `OPENAI_API_KEY` in your environment and add `--live` to either command. Live play uses `gpt-5-nano`.

## Model tasks

- Generate effects for Word Cards and Wild Cards. A Word Card takes any word as inspiration, and a Wild Card can help either fighter.
- Choose the boss’s move from available actions. The model receives the JSON it generated for earlier cards and the applied effects.
- Write a ringside review from the completed match.

Python validates the model’s card effects and applies the game rules.

## Sample run

The [saved match](runs/chain-ko-0q03_zpe/run.json) includes the final state, the move history, and the boss’s references to earlier model-generated cards. The [ringside recap](runs/chain-ko-0q03_zpe/review.txt) accompanies that run. The browser offers both files for download after a completed match.
