from agent.graph import ask_agent

def main():
    print("\n" + "=" * 62)
    print(" FINVERSE FINANCIAL INSIGHTS AGENT | LangGraph + Groq")
    print("=" * 62)
    print("Ask about Finverse documentation or supported MySQL metrics.")
    print("Type 'exit' to quit.\n")
    while True:
        try:
            question = input("You: ").strip()
            if question.lower() in {"exit", "quit"}:
                print("Finverse Agent closed.")
                break
            if not question:
                continue
            print("\nAgent:")
            print(ask_agent(question))
            print()
        except KeyboardInterrupt:
            print("\nFinverse Agent closed.")
            break
        except Exception as exc:
            print(f"\nAgent error: {type(exc).__name__}: {exc}\n")

if __name__ == "__main__":
    main()
