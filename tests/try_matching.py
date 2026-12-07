"""Manual check: python -m tests.try_matching"""
from src.db import list_subjects, list_topics
from src.matching import match_questions

SAMPLES = [
    ("Evaluate the postfix expression 5 3 + 2 * 4 -.", "Stacks"),
    ("Write an algorithm to insert a node at the beginning of a singly linked list.", "Linked lists"),
    ("Explain the quick sort algorithm with an example.", "Sorting"),
    ("Construct a binary search tree from the given keys and show its inorder traversal.", "Trees"),
    ("Find the shortest path from a source vertex using Dijkstra's algorithm.", "Graph Traversal"),
    ("What is a circular queue? Write insertion and deletion operations.", "Queues"),
    ("Define time complexity and explain Big O notation.", "Introduction"),
    ("Explain row major and column major representation of a 2-D array.", "Arrays"),
    ("What is hashing? Explain collision resolution techniques.", "Searching"),
    ("Explain the process of photosynthesis in plants.", None),  # off-topic on purpose
]


def main() -> None:
    subject = next((s for s in list_subjects() if s["code"] == "BCS301"), None)
    if subject is None:
        print("BCS301 not in the database. Upload the syllabus on the Syllabus page first.")
        return
    topics = list_topics(subject["id"])
    print(f"Matching against {len(topics)} BCS301 topics (first run loads the model, ~10 s)\n")

    matches = match_questions([q for q, _ in SAMPLES], topics)
    correct = 0
    for (q, expected), m in zip(SAMPLES, matches):
        if expected is None:
            verdict = "off-topic"
        elif m.topic_title == expected:
            verdict, correct = "OK  ", correct + 1
        else:
            verdict = f"MISS (expected {expected})"
        print(f"[{verdict}] score={m.score:.2f} -> {m.topic_title}")
        print(f"        {q[:70]}")
    print(f"\n{correct}/{len(SAMPLES) - 1} on-topic questions matched correctly")


if __name__ == "__main__":
    main()
