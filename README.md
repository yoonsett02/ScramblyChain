# ScramblyChain

ScramblyChain is a word-chain fighting game. When I was young, I played a lot of Word Chain and Scramble. Now that I need to make a game, I combined the two of them and also added some other elements to make the game interesting.

## Mechanics

1. In **Classic 1V1**, you face a single boss. Both of you start with 50 HP and the fight ends when one of you runs out.
2. In **Endless Mode**, you’d fight bosses back to back and try to defeat as many as you can before you’re knocked out and see how much score you can accumulate. 


At the start of each turn, the active fighter rolls a six-sided die. A roll of 1–5 adds that many letters to their pool and a 6 draws a random Word Card or Wild Card.

To attack, rearrange the letters in your pool to make a word that starts with the last letter of the previous word. Each letter deals one point of damage so longer words hit harder. Any letters you don’t use carry over to your next turn.

A **Word Card** lets you enter any single word without spending letters from your pool. The LLM uses your word as inspiration and decides what the card does and how strong the effect is. The same word can produce a different result each time. A **Wild Card** gives you a surprise effect that can help either fighter. You might play one hoping to finish the fight and end up giving the boss a shield.

## Play

Use Python 3.11 or newer. Start the browser game from the project folder.

```sh
python3 chain_ko_web.py
```

Open [the local arena](http://127.0.0.1:8765/), choose a mode, and select **Start fight**. For terminal play, run `python3 chain_ko.py` for Classic 1V1 or `python3 chain_ko.py --mode endless` for Endless Mode. Add `--output runs` to save a completed offline terminal run.

For live model play, set `OPENAI_API_KEY` in your environment and add `--live` to either command. Live play uses `gpt-5-nano`.

In Endless Mode, your letters, cards, and word chain carry over between bosses. You recover up to 15 HP before each new boss, which has 5 more HP than the last. You get five hints for the entire run. When a boss drops below its previous lowest HP, you earn one point for each HP below that mark. Each knockout earns 100 bonus points.

## Model tasks

- Generate effects for Word Cards and Wild Cards. A Word Card takes any word as inspiration, and a Wild Card can help either fighter.
- Choose the boss’s move from available actions. The model receives the JSON it generated for earlier cards and the applied effects.
- Write a ringside review from the completed match.

Python validates the model’s card effects and applies the game rules.

## Sample run

The [saved match](runs/chain-ko-0q03_zpe/run.json) includes the final state, the move history, and the boss’s references to earlier model-generated cards. The [ringside recap](runs/chain-ko-0q03_zpe/review.txt) accompanies that run. The browser offers both files for download after a completed match.
