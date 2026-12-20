# ESC180

My code for ESC180 (Introduction to Computer Programming) at the University of Toronto: past exam and midterm solutions, plus the course projects.

## Layout

```
2023/, 2024/, 2025/   Past exam and midterm questions, one file per question
                      (e.g. "Q3 Exam.py", "Q5 Midterm.py")
projects/
  battery/            Project 1: Battery Simulator
  gomuku/             Project 2: Gomoku AI engine
  synonyms/           Project 3: Semantic Similarity (TOEFL synonym questions)
  pong/               Pong AI for the PongAIvAI tournament
```

## Projects

### Project 1: Battery Simulator (`projects/battery/battery.py`)
Simulates a rechargeable battery's charge, temperature and health across charging, use and idle periods. It also works out how long to charge before a given amount of use (`charge_time_needed`).

```
cd projects/battery
python battery.py
```

### Project 2: Gomoku (`projects/gomuku/gomoku.py`)
An AI engine for Gomoku on an 8×8 board. It finds open, semi-open and closed sequences, picks black's best move with `search_max`, and checks for a win.

```
cd projects/gomuku
python gomoku.py
```

To play against the computer, call `play_gomoku(8)`.

### Project 3: Semantic Similarity (`projects/synonyms/synonyms.py`)
Answers TOEFL synonym questions by building semantic descriptor vectors from *War and Peace* (`wp.txt`) and *Swann's Way* (`sw.txt`), then comparing them with cosine similarity. It scores about 70% on `test.txt`.

```
cd projects/synonyms
python synonyms.py
```

### Pong (`projects/pong/`)
My entry for the ESC180 Pong AI class competition, where each student wrote a paddle AI and the AIs played each other in a tournament. `pong_ai.py` is my AI. `chaser_ai.py` is a simple opponent that follows the ball, used for testing. `PongAIvsAI.py` is the course-provided game engine that runs two AIs against each other. It needs `pygame`, listed in `projects/pong/requirements.txt`:

```
cd projects/pong
pip install -r requirements.txt
python PongAIvsAI.py
```

## Requirements

Python 3. The Pong project also needs `pygame` (see `projects/pong/requirements.txt`); the other projects use only the standard library.
