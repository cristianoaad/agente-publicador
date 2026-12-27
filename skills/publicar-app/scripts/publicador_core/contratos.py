"""Contratos de dados só com a biblioteca padrão.

Substitui, no plugin, a pequena parte do pydantic que o diagnóstico usa. Assim o
script roda em qualquer Python 3.11+ sem instalar pacotes. Recusa campo
desconhecido, tipo errado e valor fora do limite; a mensagem de erro nunca repete
o valor recebido.
"""

import json
import re
from collections.abc import Callable
from enum import Enum
from types import UnionType
from typing import Any, ClassVar, Literal, Self, Union, get_args, get_origin, get_type_hints

_MISSING: Any = object()


class ValidationError(ValueError):
    def __init__(self, model: str) -> None:
        super().__init__(f"Dados inválidos para {model}.")


class FieldInfo:
    def __init__(self, default: Any, default_factory: Any, rules: dict[str, Any]) -> None:
        self.default = default
        self.default_factory = default_factory
        self.rules = rules


def Field(default: Any = _MISSING, *, default_factory: Any = None, **rules: Any) -> Any:  # noqa: N802
    unknown = set(rules) - {"ge", "pattern", "min_length", "max_length", "strict"}
    if unknown:
        raise TypeError("Regra de campo não suportada.")
    return FieldInfo(default, default_factory, rules)


def ConfigDict(**options: Any) -> dict[str, Any]:  # noqa: N802
    return options


def model_validator(*, mode: str) -> Callable[[Any], Any]:
    if mode != "after":
        raise TypeError("Validador não suportado.")

    def mark(function: Any) -> Any:
        function.is_model_validator = True
        return function

    return mark


def _coerce(annotation: Any, value: Any) -> Any:
    origin = get_origin(annotation)
    if annotation is Any or annotation is object:
        return value
    if origin is Literal:
        if any(type(value) is type(option) and value == option for option in get_args(annotation)):
            return value
        raise ValueError
    if origin in (Union, UnionType):
        for option in get_args(annotation):
            try:
                return _coerce(option, value)
            except (ValueError, TypeError):
                continue
        raise ValueError
    if origin is list:
        if not isinstance(value, list):
            raise ValueError
        (item_type,) = get_args(annotation)
        return [_coerce(item_type, item) for item in value]
    if origin is dict:
        if not isinstance(value, dict):
            raise ValueError
        key_type, item_type = get_args(annotation)
        return {_coerce(key_type, k): _coerce(item_type, v) for k, v in value.items()}
    if annotation is None or annotation is type(None):
        if value is None:
            return None
        raise ValueError
    if isinstance(annotation, type):
        if issubclass(annotation, BaseModel):
            return annotation.model_validate(value)
        if issubclass(annotation, Enum):
            return annotation(value)
        # bool is an int in Python; keep them apart.
        if isinstance(value, annotation) and not (annotation is int and isinstance(value, bool)):
            return value
        raise ValueError
    raise TypeError("Tipo de campo não suportado.")


def _check_rules(value: Any, rules: dict[str, Any]) -> None:
    if value is None:
        return
    if "ge" in rules and value < rules["ge"]:
        raise ValueError
    if "pattern" in rules and re.search(rules["pattern"], value) is None:
        raise ValueError
    if "min_length" in rules and len(value) < rules["min_length"]:
        raise ValueError
    if "max_length" in rules and len(value) > rules["max_length"]:
        raise ValueError


def _plain(value: Any, *, as_json: bool) -> Any:
    if isinstance(value, BaseModel):
        return {
            name: _plain(getattr(value, name), as_json=as_json) for name in value.model_fields()
        }
    if isinstance(value, list):
        return [_plain(item, as_json=as_json) for item in value]
    if isinstance(value, dict):
        return {
            _plain(key, as_json=as_json): _plain(item, as_json=as_json)
            for key, item in value.items()
        }
    return value.value if as_json and isinstance(value, Enum) else value


class BaseModel:
    _cache: ClassVar[dict[type, dict[str, tuple[Any, FieldInfo]]]] = {}

    @classmethod
    def model_fields(cls) -> dict[str, tuple[Any, FieldInfo]]:
        if cls not in BaseModel._cache:
            fields = {}
            for name, annotation in get_type_hints(cls).items():
                if name.startswith("_") or get_origin(annotation) is ClassVar:
                    continue
                declared = next(
                    (base.__dict__[name] for base in cls.__mro__ if name in base.__dict__), _MISSING
                )
                info = (
                    declared if isinstance(declared, FieldInfo) else FieldInfo(declared, None, {})
                )
                fields[name] = (annotation, info)
            BaseModel._cache[cls] = fields
        return BaseModel._cache[cls]

    def __init__(self, **data: Any) -> None:
        fields = self.model_fields()
        if set(data) - set(fields):
            raise ValidationError(type(self).__name__)
        try:
            for name, (annotation, info) in fields.items():
                if name in data:
                    value = _coerce(annotation, data[name])
                    _check_rules(value, info.rules)
                elif info.default_factory is not None:
                    value = info.default_factory()
                elif info.default is not _MISSING:
                    value = info.default
                else:
                    raise ValueError
                setattr(self, name, value)
            for base in type(self).__mro__:
                for function in base.__dict__.values():
                    if getattr(function, "is_model_validator", False):
                        function(self)
        except (ValueError, TypeError, KeyError):
            raise ValidationError(type(self).__name__) from None

    @classmethod
    def model_validate(cls, value: Any) -> Self:
        if isinstance(value, cls):
            return value
        if not isinstance(value, dict) or not all(isinstance(key, str) for key in value):
            raise ValidationError(cls.__name__)
        return cls(**value)

    def model_dump(self, *, mode: str = "python", warnings: str = "error") -> dict[str, Any]:
        result: dict[str, Any] = _plain(self, as_json=mode == "json")
        return result

    def model_dump_json(self, *, indent: int | None = None) -> str:
        return json.dumps(
            self.model_dump(mode="json"),
            ensure_ascii=False,
            indent=indent,
            separators=(",", ":") if indent is None else None,
        )
