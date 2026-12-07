from collections.abc import Mapping


def check_editable_fields(
    entity: str, changes: Mapping[str, object], editable: frozenset[str]
) -> None:
    not_editable = changes.keys() - editable
    if not_editable:
        raise ValueError(f"{entity} fields cannot be updated: {sorted(not_editable)}")
