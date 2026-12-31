"""Ordered search trees and range indexes, implemented from first principles."""

from collections import deque
from dataclasses import dataclass


@dataclass
class Node:
    key: int
    value: str
    left: "Node | None" = None
    right: "Node | None" = None
    height: int = 1


def height(node: Node | None) -> int:
    return node.height if node else 0


def update(node: Node) -> Node:
    node.height = 1 + max(height(node.left), height(node.right))
    return node


def rotate_left(node: Node) -> Node:
    pivot = node.right
    assert pivot is not None
    node.right, pivot.left = pivot.left, node
    update(node)
    return update(pivot)


def rotate_right(node: Node) -> Node:
    pivot = node.left
    assert pivot is not None
    node.left, pivot.right = pivot.right, node
    update(node)
    return update(pivot)


class SearchTree:
    """BST with optional AVL rebalancing. Duplicate keys replace their value."""

    def __init__(self, avl: bool = False):
        self.root: Node | None = None
        self.avl = avl

    def _balance(self, node: Node) -> Node:
        update(node)
        if not self.avl:
            return node
        diff = height(node.left) - height(node.right)
        if diff > 1:
            assert node.left
            if height(node.left.left) < height(node.left.right):
                node.left = rotate_left(node.left)
            return rotate_right(node)
        if diff < -1:
            assert node.right
            if height(node.right.right) < height(node.right.left):
                node.right = rotate_right(node.right)
            return rotate_left(node)
        return node

    def insert(self, key: int, value: str) -> None:
        def visit(node):
            if node is None:
                return Node(key, value)
            if key < node.key:
                node.left = visit(node.left)
            elif key > node.key:
                node.right = visit(node.right)
            else:
                node.value = value
            return self._balance(node)

        self.root = visit(self.root)

    def search(self, key: int) -> Node | None:
        node = self.root
        while node and node.key != key:
            node = node.left if key < node.key else node.right
        return node

    def delete(self, key: int) -> None:
        def visit(node, k):
            if not node:
                return None
            if k < node.key:
                node.left = visit(node.left, k)
            elif k > node.key:
                node.right = visit(node.right, k)
            else:
                if node.left is None:
                    return node.right
                if node.right is None:
                    return node.left
                successor = node.right
                while successor.left:
                    successor = successor.left
                node.key, node.value = successor.key, successor.value
                node.right = visit(node.right, successor.key)
            return self._balance(node)

        self.root = visit(self.root, key)

    def depth(self, key: int) -> int | None:
        node, depth = self.root, 0
        while node:
            if node.key == key:
                return depth
            node, depth = (node.left if key < node.key else node.right), depth + 1
        return None

    def traverse(self, order: str = "inorder") -> list[int]:
        if order == "level":
            queue, result = deque([self.root] if self.root else []), []
            while queue:
                node = queue.popleft()
                result.append(node.key)
                queue.extend(x for x in (node.left, node.right) if x)
            return result
        if order not in ("inorder", "preorder", "postorder"):
            raise ValueError("unknown traversal")
        result = []

        def visit(node):
            if node is None:
                return
            if order == "preorder":
                result.append(node.key)
            visit(node.left)
            if order == "inorder":
                result.append(node.key)
            visit(node.right)
            if order == "postorder":
                result.append(node.key)

        visit(self.root)
        return result


class SegmentTree:
    """Range-sum queries, point updates, half-open [left,right)."""

    def __init__(self, values: list[int]):
        self.n = len(values)
        self.size = 1
        while self.size < self.n:
            self.size *= 2
        self.tree = [0] * (2 * self.size)
        self.tree[self.size : self.size + self.n] = values
        for i in range(self.size - 1, 0, -1):
            self.tree[i] = self.tree[2 * i] + self.tree[2 * i + 1]

    def set(self, index: int, value: int) -> None:
        if not 0 <= index < self.n:
            raise IndexError(index)
        i = index + self.size
        self.tree[i] = value
        while i > 1:
            i //= 2
            self.tree[i] = self.tree[i * 2] + self.tree[i * 2 + 1]

    def query(self, left: int, right: int) -> int:
        if not 0 <= left <= right <= self.n:
            raise IndexError((left, right))
        left, right, total = left + self.size, right + self.size, 0
        while left < right:
            if left % 2:
                total += self.tree[left]
                left += 1
            if right % 2:
                right -= 1
                total += self.tree[right]
            left //= 2
            right //= 2
        return total


class Fenwick:
    """Point updates and prefix/range sums using low-bit decomposition."""

    def __init__(self, values: list[int]):
        self.n = len(values)
        self.tree = [0] * (self.n + 1)
        for i, v in enumerate(values):
            self.add(i, v)

    def add(self, index: int, delta: int) -> None:
        if not 0 <= index < self.n:
            raise IndexError(index)
        i = index + 1
        while i <= self.n:
            self.tree[i] += delta
            i += i & -i

    def prefix(self, end: int) -> int:
        if not 0 <= end <= self.n:
            raise IndexError(end)
        total = 0
        while end:
            total += self.tree[end]
            end -= end & -end
        return total

    def query(self, left: int, right: int) -> int:
        if not 0 <= left <= right <= self.n:
            raise IndexError((left, right))
        return self.prefix(right) - self.prefix(left)


class LazySegmentTree:
    """Range addition and range sums; lazily propagate increments."""

    def __init__(self, values: list[int]):
        self.n = len(values)
        self.sums = [0] * (4 * max(1, self.n))
        self.lazy = [0] * len(self.sums)

        def build(i, segment_start, segment_end):
            if segment_end - segment_start == 1:
                self.sums[i] = values[segment_start]
                return
            m = (segment_start + segment_end) // 2
            build(2 * i, segment_start, m)
            build(2 * i + 1, m, segment_end)
            self.sums[i] = self.sums[2 * i] + self.sums[2 * i + 1]

        if self.n:
            build(1, 0, self.n)

    def _apply(self, i, segment_start, segment_end, delta):
        self.sums[i] += delta * (segment_end - segment_start)
        self.lazy[i] += delta

    def _push(self, i, segment_start, segment_end):
        delta = self.lazy[i]
        if delta and segment_end - segment_start > 1:
            m = (segment_start + segment_end) // 2
            self._apply(i * 2, segment_start, m, delta)
            self._apply(i * 2 + 1, m, segment_end, delta)
            self.lazy[i] = 0

    def _run(self, left, right, delta):
        if not 0 <= left <= right <= self.n:
            raise IndexError((left, right))

        def visit(i, segment_start, segment_end):
            if right <= segment_start or segment_end <= left:
                return 0
            if left <= segment_start and segment_end <= right:
                if delta is not None:
                    self._apply(i, segment_start, segment_end, delta)
                return self.sums[i]
            self._push(i, segment_start, segment_end)
            m = (segment_start + segment_end) // 2
            result = visit(2 * i, segment_start, m) + visit(2 * i + 1, m, segment_end)
            if delta is not None:
                self.sums[i] = self.sums[2 * i] + self.sums[2 * i + 1]
            return result

        return visit(1, 0, self.n) if left < right else 0

    def add_range(self, left, right, delta):
        self._run(left, right, delta)

    def query(self, left, right):
        return self._run(left, right, None)


class RangeFenwick:
    """Two BITs support range additions and range sums in O(log n)."""

    def __init__(self, values: list[int]):
        self.n = len(values)
        self.b1 = Fenwick([0] * (self.n + 1))
        self.b2 = Fenwick([0] * (self.n + 1))
        for i, v in enumerate(values):
            self.add_range(i, i + 1, v)

    def add_range(self, left: int, right: int, delta: int):
        if not 0 <= left <= right <= self.n:
            raise IndexError((left, right))
        self.b1.add(left, delta)
        self.b1.add(right, -delta)
        self.b2.add(left, delta * left)
        self.b2.add(right, -delta * right)

    def prefix(self, end: int) -> int:
        if not 0 <= end <= self.n:
            raise IndexError(end)
        return end * self.b1.prefix(end) - self.b2.prefix(end)

    def query(self, left: int, right: int) -> int:
        if not 0 <= left <= right <= self.n:
            raise IndexError((left, right))
        return self.prefix(right) - self.prefix(left)
