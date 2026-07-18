from unirag.analytics.engine import ReasoningEngine

DOC_PATH = r"docs\research\rag-bangladesh-university-chatbot\Bangladesh_University_Knowledge_Base.md"


def main():
    import sys

    engine = ReasoningEngine(DOC_PATH)

    if len(sys.argv) > 1:
        query = ' '.join(sys.argv[1:])
        result = engine.simulate(query)
        print(result.response)
    else:
        engine.interactive()


if __name__ == "__main__":
    main()
