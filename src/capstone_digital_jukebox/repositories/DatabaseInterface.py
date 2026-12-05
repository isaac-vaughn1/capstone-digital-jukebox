# repositories.py
from abc import ABC, abstractmethod
from typing import Callable, Generic, Optional, TypeVar

T = TypeVar("T")


class Repository(ABC, Generic[T]):
    @abstractmethod
    def get(self, entity_id: str) -> Optional[T]: ...

    @abstractmethod
    def save(self, entity: T) -> None: ...

    @abstractmethod
    def delete(self, entity_id: str) -> None: ...


class InMemoryRepository(Repository[T]):
    def __init__(self, id_of: Callable[[T], str]):
        self._id_of = id_of
        self._items: dict[str, T] = {}

    def get(self, entity_id):
        return self._items.get(entity_id)

    def save(self, entity):
        self._items[self._id_of(entity)] = entity

    def delete(self, entity_id):
        self._items.pop(entity_id, None)

    def _where(self, pred: Callable[[T], bool]) -> list[T]:   # helper for subclasses
        return [e for e in self._items.values() if pred(e)]