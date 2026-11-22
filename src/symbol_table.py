
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


# ==============================
# Symbol Table Error
# ==============================

class SymbolTableError(Exception):
    """Raised when a symbol table error occurs."""
    pass


# ==============================
# Symbol Definition
# ==============================

@dataclass
class Symbol:

    name: str
    kind: str
    data_type: str

    scope_id: int
    scope_path: str

    declaration_span: Optional[object] = None

    parameters: tuple = ()
    defined: bool = False

    definition_span: Optional[object] = None

    references: list = field(default_factory=list)

    # NEW: Number of elements for an array symbol
    array_size: Optional[int] = None


# ==============================
# Scope Definition
# ==============================

@dataclass
class Scope:

    scope_id: int
    kind: str
    name: str

    parent: Optional[Scope] = None

    symbols: dict = field(default_factory=dict)

    path: str = ""


# ==============================
# Symbol Table
# ==============================

class SymbolTable:

    def __init__(self):

        self.global_scope = Scope(
            scope_id=0,
            kind="global",
            name="global",
            path="global"
        )

        self.scope_stack = [
            self.global_scope
        ]

        self.scopes = [
            self.global_scope
        ]

        self.functions = {}

        self.all_symbols = []

        self.next_scope_id = 1

    # ==========================
    # Current Scope
    # ==========================

    @property
    def current_scope(self):

        return self.scope_stack[-1]

    @property
    def current_depth(self):

        return len(self.scope_stack) - 1

    # ==========================
    # Create New Scope
    # ==========================

    def push_scope(self, kind, name=""):

        parent = self.current_scope

        scope_id = self.next_scope_id
        self.next_scope_id += 1

        scope_name = name or str(scope_id)

        path = (
            f"{parent.path}/{kind}:{scope_name}"
        )

        new_scope = Scope(
            scope_id=scope_id,
            kind=kind,
            name=scope_name,
            parent=parent,
            path=path
        )

        self.scope_stack.append(new_scope)
        self.scopes.append(new_scope)

        return new_scope

    # ==========================
    # Exit Current Scope
    # ==========================

    def pop_scope(self):

        if len(self.scope_stack) == 1:

            raise SymbolTableError(
                "Cannot remove global scope"
            )

        return self.scope_stack.pop()

    # ==========================
    # Define Variable / Array
    # ==========================

    def define_variable(
        self,
        name,
        kind="local",
        data_type="int",
        span=None,
        array_size=None
    ):

        scope = self.current_scope

        if name in scope.symbols:

            raise SymbolTableError(
                f"Duplicate declaration of '{name}' "
                f"in scope '{scope.path}'"
            )

        symbol = Symbol(
            name=name,
            kind=kind,
            data_type=data_type,
            scope_id=scope.scope_id,
            scope_path=scope.path,
            declaration_span=span,
            array_size=array_size
        )

        scope.symbols[name] = symbol

        self.all_symbols.append(symbol)

        return symbol

    # ==========================
    # Declare / Define Function
    # ==========================

    def declare_function(
        self,
        name,
        return_type,
        parameters,
        span=None,
        is_definition=False
    ):

        parameter_types = tuple(
            p.param_type if hasattr(p, "param_type") else p
            for p in parameters
        )

        existing = self.functions.get(name)

        if existing is not None:

            if (
                existing.data_type != return_type
                or existing.parameters != parameter_types
            ):

                raise SymbolTableError(
                    f"Incompatible declaration of "
                    f"function '{name}'"
                )

            if is_definition:

                if existing.defined:

                    raise SymbolTableError(
                        f"Multiple definitions of "
                        f"function '{name}'"
                    )

                existing.defined = True
                existing.definition_span = span

            return existing

        symbol = Symbol(
            name=name,
            kind="function",
            data_type=return_type,
            scope_id=0,
            scope_path="global",
            declaration_span=span,
            parameters=parameter_types,
            defined=is_definition,
            definition_span=span if is_definition else None
        )

        self.functions[name] = symbol

        self.global_scope.symbols[name] = symbol

        self.all_symbols.append(symbol)

        return symbol

    # ==========================
    # Variable / Array Lookup
    # ==========================

    def lookup_variable(self, name):

        for scope in reversed(self.scope_stack):

            symbol = scope.symbols.get(name)

            if symbol is not None:

                if symbol.kind in (
                    "local",
                    "parameter",
                    "array"
                ):
                    return symbol

        return None

    # ==========================
    # Function Lookup
    # ==========================

    def lookup_function(self, name):

        return self.functions.get(name)

    # ==========================
    # Record Name Reference
    # ==========================

    def add_reference(self, symbol, span=None):

        if symbol is not None and span is not None:

            symbol.references.append(span)

    # ==========================
    # Symbol Table Output
    # ==========================

    def dump(self):

        lines = [
            "========== SYMBOL TABLE =========="
        ]

        for symbol in self.all_symbols:

            if symbol.kind == "function":

                parameters = (
                    ", ".join(symbol.parameters)
                    if symbol.parameters
                    else "void"
                )

                signature = (
                    f"{symbol.data_type} "
                    f"{symbol.name}({parameters})"
                )

                status = (
                    "defined"
                    if symbol.defined
                    else "declared"
                )

                description = (
                    f"FUNCTION {signature} [{status}]"
                )

            elif symbol.kind == "array":

                description = (
                    f"ARRAY {symbol.data_type} "
                    f"{symbol.name}[{symbol.array_size}]"
                )

            else:

                description = (
                    f"{symbol.kind.upper()} "
                    f"{symbol.data_type} "
                    f"{symbol.name}"
                )

            if symbol.declaration_span:

                location = (
                    f"{symbol.declaration_span.start_line}:"
                    f"{symbol.declaration_span.start_column}"
                )

            else:

                location = "unknown"

            lines.append(
                f"{description} | "
                f"Scope: {symbol.scope_path} | "
                f"Declared at: {location}"
            )

            for reference in symbol.references:

                lines.append(
                    f"    Reference: "
                    f"{reference.start_line}:"
                    f"{reference.start_column}"
                )

        lines.append(
            "=================================="
        )

        return "\n".join(lines)
