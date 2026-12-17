#!/usr/bin/env python3
"""Tattoo ink chatbot. Run with no arguments to chat, or pass one question."""
import sys
import time
from chatlog import NOTICE, ChatLog
from llm import CONFIG, ModelError
from reply import Bot

def main():
    args = sys.argv[1:]
    bot = Bot(use_model="--no-model" not in args)
    log = ChatLog(CONFIG, on="--no-log" not in args)
    bot.ask_about_numbers = log.on      # a number is only asked about when a record is being kept
    question = " ".join(a for a in args if not a.startswith("--"))
    def answer(q):
        started = time.monotonic()
        try:
            out = bot.reply(q)
        except ModelError as e:
            log.turn(q, "", bot.last, round(time.monotonic() - started, 1), error=str(e),
                     state=bot.state)
            print(f"\nThe chatbot could not answer: {e}\nThe address is set by model_url in config.toml.\n", file=sys.stderr)
            return 1
        log.turn(q, out, bot.last, round(time.monotonic() - started, 1), state=bot.state)
        print("\n" + out + "\n", flush=True)
        return 0
    if question:
        code = answer(question)
        log.close()
        return code
    print(f"Tattoo ink chatbot (model at {CONFIG['model_url']}). Type 'new' for a new conversation or 'quit' to leave.")
    print(NOTICE + "\n" if log.on else "This conversation is not being saved.\n")
    print(bot.db.notices["medical_warning"]["text"] + "\n")
    print(bot.db.instr["opening_line"] + "\n")
    while True:
        try:
            q = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            log.close()
            return 0
        if q.lower() in ("quit", "exit"):
            log.ask_for_the_record(input)
            log.close()
            return 0
        if q.lower() == "forget":
            gone = log.forget()
            print("\nDeleted." if gone else "\nNothing was being saved.",
                  "This conversation is not on record. Type 'new' to start again.\n")
        elif q.lower() == "new":
            bot.reset()
            log.ask_for_the_record(input)
            log.close()                 # each conversation is its own record
            log.start()
            print("\n" + bot.db.instr["opening_line"] + "\n")
        elif q:
            answer(q)

if __name__ == "__main__":
    sys.exit(main())
