# 비슷한 단어
# https://acmicpc.net/problem/2179

import sys


class Node:
    __slots__ = ("end", "first", "children")

    def __init__(self, end: int, first: int) -> None:
        self.end = end
        self.first = first
        self.children: dict[int, Node] = {}


def insert(root: Node, words: list[bytes], j: int) -> tuple[int, int]:
    word = words[j]
    node = root
    depth = 0

    while depth < len(word):
        ch = word[depth]
        nxt = node.children.get(ch)
        if nxt is None:
            node.children[ch] = Node(len(word), j)
            return depth, node.first

        # 간선에 적힌 문자열은 기존 단어의 해당 구간을 참조한다.
        other = words[nxt.first]
        limit = min(len(word), nxt.end)
        depth += 1
        while depth < limit and word[depth] == other[depth]:
            depth += 1

        if depth == nxt.end:
            node = nxt
            continue

        # 간선 중간에서 갈라지거나 단어가 끝나면 그 위치에 노드를 만든다.
        mid = Node(depth, nxt.first)
        node.children[ch] = mid
        mid.children[other[depth]] = nxt
        if depth < len(word):
            mid.children[word[depth]] = Node(len(word), j)
        return depth, mid.first

    return depth, node.first


def solve() -> None:
    rd = sys.stdin.buffer.readline
    words = [rd().strip() for _ in range(int(rd()))]

    root = Node(0, 0)
    best = (0, 0, 1)  # 공통 접두사가 없으면 입력의 첫 두 단어.
    for j in range(len(words)):
        depth, i = insert(root, words, j)
        if depth:
            best = min(best, (-depth, i, j))

    _, i, j = best
    print(words[i].decode(), words[j].decode(), sep="\n")


if __name__ == "__main__":
    solve()
