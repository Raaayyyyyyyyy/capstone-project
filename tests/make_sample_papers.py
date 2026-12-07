"""Create two SYNTHETIC BCS301-style question papers for testing.

Written by us to resemble a typical university layout. They are NOT real
exam papers. Run: python -m tests.make_sample_papers
"""
import textwrap
from pathlib import Path

import pymupdf

OUT = Path("data/samples")

PAPERS = {
    "paper_2023_sample.pdf": ("2022-23", [
        "Define Abstract Data Type with an example.",
        "What is the time complexity of binary search? Justify.",
        "Differentiate between an array and a linked list.",
        "What is a circular queue? Mention one advantage.",
        "Convert the infix expression A+B*C into postfix.",
        "Define a complete binary tree.",
        "What is a collision in hashing?",
        "List any two applications of a stack.",
        "What is a spanning tree?",
        "Define Big Oh notation.",
    ], [
        "Explain row major and column major representation of a two-dimensional array and derive the address formula.",
        "Write an algorithm to insert and delete a node in a doubly linked list.",
        "Evaluate the postfix expression 6 2 3 + - 3 8 2 / + * 2 ^ 3 + using a stack.",
        "Explain the Tower of Hanoi problem and write a recursive solution.",
        "Explain priority queue and its implementation using an array.",
    ], [
        "Sort the elements 25, 17, 31, 13, 2 using quick sort and show each step.",
        "Explain merge sort with an example and derive its time complexity.",
        "Construct a binary search tree from the keys 50, 30, 70, 20, 40, 60, 80 and show the inorder, preorder and postorder traversals.",
        "Explain AVL tree rotations with examples.",
        "Explain Dijkstra's shortest path algorithm with an example.",
    ]),
    "paper_2024_sample.pdf": ("2023-24", [
        "What is meant by time-space trade-off?",
        "Differentiate between a stack and a queue.",
        "What are sparse matrices? Give an example.",
        "Write the algorithm for bubble sort.",
        "What is a threaded binary tree?",
        "Define the degree of a vertex in a graph.",
        "What is tail recursion?",
        "Mention the advantages of a doubly linked list.",
        "What is a heap? Differentiate between max heap and min heap.",
        "Define the adjacency matrix representation of a graph.",
    ], [
        "Explain the representation of a polynomial using a linked list and add two polynomials.",
        "Write algorithms for push and pop operations on a stack implemented using an array.",
        "Convert the infix expression (A+B)*(C-D)/E into postfix and prefix using a stack.",
        "Explain circular queue operations with an algorithm and an example.",
        "Explain the principles of recursion and write a recursive function for the Fibonacci series.",
    ], [
        "Explain heap sort with an example and analyse its complexity.",
        "Explain binary search and write a program for it.",
        "Describe hashing and the collision resolution techniques with examples.",
        "Explain Kruskal's algorithm for finding a minimum cost spanning tree.",
        "Explain depth first search and breadth first search traversals with an example.",
    ]),
}


def build(filename: str, year: str, q1: list, q2: list, q3: list) -> None:
    lines = [
        "Printed Pages: 2        Sub Code: BCS301",
        "Roll No.:",
        f"B.TECH (SEM III) THEORY EXAMINATION {year}",
        "DATA STRUCTURE",
        "Time: 3 Hours                    Total Marks: 100",
        "Note: Attempt all Sections. If require any missing data, then choose suitably.",
        "",
        "SECTION A",
        "1. Attempt all questions in brief.                2 x 10 = 20",
    ]
    lines += [f"{chr(97 + i)}. {q}" for i, q in enumerate(q1)]
    lines += ["", "SECTION B", "2. Attempt any three of the following:        10 x 3 = 30"]
    lines += [f"{chr(97 + i)}. {q}" for i, q in enumerate(q2)]
    lines += ["", "SECTION C", "3. Attempt any three of the following:        10 x 3 = 30"]
    lines += [f"{chr(97 + i)}. {q}" for i, q in enumerate(q3)]

    doc = pymupdf.open()
    page = doc.new_page()
    y = 60
    for line in lines:
        for chunk in (textwrap.wrap(line, 95) or [""]):
            if y > 780:
                page = doc.new_page()
                y = 60
            page.insert_text((50, y), chunk, fontsize=10)
            y += 15
    OUT.mkdir(parents=True, exist_ok=True)
    doc.save(str(OUT / filename))
    doc.close()


if __name__ == "__main__":
    for name, (year, q1, q2, q3) in PAPERS.items():
        build(name, year, q1, q2, q3)
        print("created", OUT / name)
