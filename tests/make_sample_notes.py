"""Create SYNTHETIC study notes covering only 5 of the 10 BCS301 topics.

Not real notes. Run: python -m tests.make_sample_notes
"""
import textwrap
from pathlib import Path

import pymupdf

NOTES = [
    ("Arrays",
     "An array is a collection of elements of the same type stored in contiguous memory "
     "locations. A one dimensional array is accessed using an index. A two dimensional array "
     "can be stored in row major order or column major order. In row major order the elements "
     "of the first row are stored first, then the second row, and so on. The address of "
     "element A[i][j] in row major order is base + ((i * columns) + j) * size. Sparse matrices "
     "contain mostly zero elements, so they are stored using a triplet representation to save "
     "space."),
    ("Linked Lists",
     "A linked list is a linear collection of nodes where each node holds data and a pointer "
     "to the next node. In a singly linked list we can move only forward. A doubly linked list "
     "has two pointers per node, next and previous, so we can traverse in both directions. In a "
     "circular linked list the last node points back to the first node. Insertion at the "
     "beginning needs only pointer changes: create the new node, set its next to head, then "
     "move head. Deletion needs us to find the previous node and bypass the node being removed. "
     "Polynomials can be represented with a linked list where each node stores a coefficient "
     "and an exponent."),
    ("Stacks",
     "A stack is a data structure that follows the last in first out rule. Push adds an "
     "element on top and pop removes the top element. Overflow happens when we push into a full "
     "stack and underflow when we pop from an empty stack. Stacks are used to convert infix "
     "expressions to postfix and to evaluate postfix expressions. In evaluation we scan the "
     "expression, push operands, and when an operator comes we pop two operands, apply the "
     "operator and push the result. Recursion also uses a stack, because every function call "
     "is kept on the call stack. The Tower of Hanoi is a classic recursive problem."),
    ("Queues",
     "A queue follows the first in first out rule. Elements are added at the rear and removed "
     "from the front. In a simple array queue, space at the front is wasted after deletions, so "
     "a circular queue is used where the rear wraps around to the beginning. A double ended "
     "queue allows insertion and deletion at both ends. In a priority queue every element has "
     "a priority and the element with the highest priority is removed first."),
    ("Sorting",
     "Bubble sort repeatedly compares adjacent elements and swaps them if they are in the "
     "wrong order, so the largest element moves to the end in each pass. Its time complexity "
     "is order n squared. Selection sort picks the smallest element and places it at the front. "
     "Insertion sort builds the sorted list one element at a time. Quick sort chooses a pivot, "
     "partitions the array around it, and sorts both parts recursively, with average time order "
     "n log n. Merge sort divides the array into halves, sorts each half and merges them, and "
     "always takes order n log n time."),
]

if __name__ == "__main__":
    doc = pymupdf.open()
    for title, body in NOTES:
        page = doc.new_page()
        page.insert_text((50, 60), title, fontsize=14)
        y = 90
        for line in textwrap.wrap(body, 95):
            page.insert_text((50, y), line, fontsize=10)
            y += 15
    out = Path("data/samples/notes_sample.pdf")
    out.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(out))
    print("created", out)
