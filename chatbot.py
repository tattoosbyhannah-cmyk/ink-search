#!/usr/bin/env python3
"""Tattoo ink chatbot. Run with no arguments to chat, or pass one question."""
import sys
from llm import CONFIG, ModelError
from reply import Bot

def main():
    args = sys.argv[1:]
    bot = Bot(use_model="--no-model" not in args)
    question = " ".join(a for a in args if not a.startswith("--"))
    def answer(q):
        try:
            print("\n" + bot.reply(q) + "\n", flush=True)
            return 0
        except ModelError as e:
            print(f"\nThe chatbot could not answer: {e}\nThe address is set by model_url in config.toml.\n", file=sys.stderr)
            return 1
    if question:
        return answer(question)
    print(f"Tattoo ink chatbot (model at {CONFIG['model_url']}). Type 'new' for a new conversation or 'quit' to leave.\n")
    print(bot.db.instr["opening_line"] + "\n")
    while True:
        try:
            q = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return 0
        if q.lower() in ("quit", "exit"):
            return 0
        if q.lower() == "new":
            bot.reset()
            print("\n" + bot.db.instr["opening_line"] + "\n")
        elif q:
            answer(q)

if __name__ == "__main__":
    sys.exit(main())
