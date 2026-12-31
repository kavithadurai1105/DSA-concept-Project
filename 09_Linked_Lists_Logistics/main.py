"""Synthetic logistics dispatch route manager; not a road navigation service."""

from __future__ import annotations

from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field
from random import Random


@dataclass(frozen=True, order=True)
class Stop:
    eta_min: int
    stop_id: str
    parcels: int = 1

    def __post_init__(self):
        if self.eta_min < 0 or self.parcels < 1 or not self.stop_id:
            raise ValueError("invalid stop")


@dataclass(eq=False)
class Node:
    value: Stop
    next: Node | None = None
    previous: Node | None = None
    _owner: object | None = field(default=None, repr=False)


class LinkedRoute:
    """Singly-, doubly-, or circular singly-linked dispatch list."""

    def __init__(self, stops: Iterable[Stop] = (), *, doubly=False, circular=False):
        if doubly and circular:
            raise ValueError("choose doubly or circular singly")
        self.head = self.tail = None
        self._owner = object()
        self.doubly, self.circular, self.size = doubly, circular, 0
        for stop in stops:
            self.append(stop)

    def __iter__(self) -> Iterator[Stop]:
        node = self.head
        for _ in range(self.size):
            if node is None:
                raise RuntimeError("broken chain")
            yield node.value
            node = node.next

    def append(self, stop: Stop) -> Node:
        new = Node(stop, _owner=self._owner)
        if not self.head:
            self.head = self.tail = new
        else:
            assert self.tail
            self.tail.next = new
            if self.doubly:
                new.previous = self.tail
            self.tail = new
        if self.circular:
            self.tail.next = self.head
        self.size += 1
        return new

    def find(self, stop_id: str) -> Node | None:
        node = self.head
        for _ in range(self.size):
            assert node is not None
            if node.value.stop_id == stop_id:
                return node
            node = node.next
        return None

    def insert_after_known(self, node: Node, stop: Stop) -> Node:
        """O(1) insertion; reject foreign or detached cursor nodes."""
        if node._owner is not self._owner:
            raise ValueError("cursor does not belong to this route")
        new = Node(stop, node.next, _owner=self._owner)
        if self.doubly:
            new.previous = node
            if node.next:
                node.next.previous = new
        node.next = new
        if self.tail is node:
            self.tail = new
        self.size += 1
        return new

    def insert_after(self, stop_id: str, stop: Stop) -> Node:
        target = self.find(stop_id)
        if target is None:
            raise KeyError(stop_id)
        return self.insert_after_known(target, stop)

    def remove(self, stop_id: str) -> Stop:
        prev, current = None, self.head
        for _ in range(self.size):
            assert current
            if current.value.stop_id == stop_id:
                break
            prev, current = current, current.next
        else:
            raise KeyError(stop_id)
        if self.size == 1:
            self.head = self.tail = None
        else:
            if prev:
                prev.next = current.next
            else:
                self.head = current.next
            if current is self.tail:
                self.tail = prev
            if self.doubly and current.next:
                current.next.previous = prev
            if self.circular:
                self.tail.next = self.head
        self.size -= 1
        current.next = current.previous = None
        current._owner = None
        return current.value

    def reverse_iterative(self) -> None:
        if not self.head:
            return
        old_head = self.head
        if self.circular:
            self.tail.next = None
        previous, current = None, self.head
        while current:
            following = current.next
            current.next = previous
            if self.doubly:
                current.previous = following
            previous, current = current, following
        self.head, self.tail = previous, old_head
        if self.circular:
            self.tail.next = self.head

    def reverse_recursive(self):
        """Reverse singly linked linear list; limited to small routes."""
        if self.doubly or self.circular:
            raise ValueError("recursive demo supports singly linear routes only")
        if self.size > 500:
            raise ValueError("use iterative reversal for routes over 500 stops")

        def visit(node, prev=None):
            if node is None:
                return prev
            following = node.next
            node.next = prev
            return visit(following, node)

        self.head, self.tail = visit(self.head), self.head

    def middle(self) -> Stop | None:
        """Second middle for an even-sized linear list; bounded circular lookup."""
        if self.circular:
            node = self.head
            for _ in range(self.size // 2):
                node = node.next
            return node.value if node else None
        slow = fast = self.head
        while fast and fast.next:
            slow = slow.next
            fast = fast.next.next
        return slow.value if slow else None


def floyd_cycle(head: Node | None) -> Node | None:
    """Return first node in cycle or None; intentional circle also detects."""
    slow = fast = head
    while fast and fast.next:
        slow, fast = slow.next, fast.next.next
        if slow is fast:
            first = head
            while first is not slow:
                first, slow = first.next, slow.next
            return first
    return None


def merge_sorted(left: LinkedRoute, right: LinkedRoute) -> LinkedRoute:
    """Copy two sorted routes into a new route, stable on ties."""
    a, b = iter(left), iter(right)
    x, y = next(a, None), next(b, None)
    out = LinkedRoute()
    while x is not None or y is not None:
        if y is None or (x is not None and x <= y):
            out.append(x)
            x = next(a, None)
        else:
            out.append(y)
            y = next(b, None)
    return out


def generate_stops(n: int, seed=42) -> list[Stop]:
    rng = Random(seed)
    return [Stop(8 * i, f"S{i:04}", rng.randint(1, 12)) for i in range(n)]


def main():
    route = LinkedRoute(generate_stops(6), doubly=True)
    print("Synthetic original route:", [s.stop_id for s in route])
    route.insert_after("S0002", Stop(19, "RUSH", 4))
    route.remove("S0004")
    print("After dispatch amendments:", [s.stop_id for s in route])
    print("Middle:", route.middle())
    route.reverse_iterative()
    print("Reverse:", [s.stop_id for s in route])
    ring = LinkedRoute(generate_stops(3), circular=True)
    print("Circular route cycle entry:", floyd_cycle(ring.head).value.stop_id)
    print(
        "Merge:",
        [
            s.stop_id
            for s in merge_sorted(
                LinkedRoute(generate_stops(2)), LinkedRoute([Stop(4, "OTHER")])
            )
        ],
    )


if __name__ == "__main__":
    main()
