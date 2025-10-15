from __future__ import annotations

from abc import ABC, abstractmethod

from app.metaprogramming.contract_meta import ContractMeta


class BaseContract(ABC, metaclass=ContractMeta):
    """Abstract base for classes that must follow the ContractMeta rules.

    Subclasses must:
    - Set API_NAME: str
    - Implement execute(self, **kwargs)
    """

    API_NAME: str # subclasses must set

    @abstractmethod
    def execute(self, **kwargs): # pragma: no cover - abstract
        """Perform the action for this contract."""
        raise NotImplementedError