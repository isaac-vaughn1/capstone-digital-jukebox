# repositories.py
from abc import ABC, abstractmethod
from typing import Callable, Generic, Optional, TypeVar

T = TypeVar("T")
K = TypeVar("K")


class Repository(ABC, Generic[T, K]):
    @abstractmethod
    def get(self, entity_id: K) -> Optional[T]: ...

    @abstractmethod
    def save(self, entity: T) -> None: ...

    @abstractmethod
    def delete(self, entity_id: K) -> None: ...


class InMemoryRepository(Repository[T, K]):
    def __init__(self, id_of: Callable[[T], K]):
        self._id_of = id_of
        self._items: dict[K, T] = {}

    def get(self, entity_id: K) -> Optional[T]:
        return self._items.get(entity_id)

    def save(self, entity: T) -> None:
        self._items[self._id_of(entity)] = entity

    def delete(self, entity_id: K) -> None:
        self._items.pop(entity_id, None)

    def _where(self, pred: Callable[[T], bool]) -> list[T]:   # helper for subclasses
        return [e for e in self._items.values() if pred(e)]