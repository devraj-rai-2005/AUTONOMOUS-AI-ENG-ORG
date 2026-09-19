import ast
from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class ParameterInfo:
    name: str
    type_annotation: Optional[str] = None
    default_value: Optional[str] = None


@dataclass
class FunctionSymbol:
    name: str
    line_start: int
    line_end: int
    is_async: bool
    docstring: Optional[str]
    parameters: List[ParameterInfo] = field(default_factory=list)
    return_type: Optional[str] = None


@dataclass
class ClassSymbol:
    name: str
    line_start: int
    line_end: int
    docstring: Optional[str]
    base_classes: List[str] = field(default_factory=list)
    methods: List[FunctionSymbol] = field(default_factory=list)


@dataclass
class ImportInfo:
    source: str
    imported_names: List[str]
    is_from_import: bool
    line_number: int


@dataclass
class FileParsedManifest:
    file_path: str
    language: str
    imports: List[ImportInfo] = field(default_factory=list)
    classes: List[ClassSymbol] = field(default_factory=list)
    functions: List[FunctionSymbol] = field(default_factory=list)
    raw_loc: int = 0
    parse_error: Optional[str] = None


class ASTExtractor(ast.NodeVisitor):
    def __init__(self, file_path: str, source_code: str) -> None:
        self.file_path = file_path
        self.source_code = source_code
        self.imports: List[ImportInfo] = []
        self.classes: List[ClassSymbol] = []
        self.functions: List[FunctionSymbol] = []
        self._current_class: Optional[ClassSymbol] = None

    def _unparse(self, node: Optional[ast.AST]) -> Optional[str]:
        if node is None:
            return None
        try:
            return ast.unparse(node)
        except Exception:
            return None

    def visit_Import(self, node: ast.Import) -> None:
        names = [alias.name for alias in node.names]
        self.imports.append(
            ImportInfo(
                source="",
                imported_names=names,
                is_from_import=False,
                line_number=node.lineno,
            )
        )
        self.generic_visit(node)

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        source = node.module or ""
        names = [alias.name for alias in node.names]
        self.imports.append(
            ImportInfo(
                source=source,
                imported_names=names,
                is_from_import=True,
                line_number=node.lineno,
            )
        )
        self.generic_visit(node)

    def _parse_params(self, args_node: ast.arguments) -> List[ParameterInfo]:
        params: List[ParameterInfo] = []
        defaults_offset = len(args_node.args) - len(args_node.defaults)

        for i, arg in enumerate(args_node.args):
            default_val = None
            if i >= defaults_offset:
                def_idx = i - defaults_offset
                default_val = self._unparse(args_node.defaults[def_idx])

            params.append(
                ParameterInfo(
                    name=arg.arg,
                    type_annotation=self._unparse(arg.annotation),
                    default_value=default_val,
                )
            )
        return params

    def _parse_function(self, node: ast.FunctionDef | ast.AsyncFunctionDef) -> FunctionSymbol:
        return FunctionSymbol(
            name=node.name,
            line_start=node.lineno,
            line_end=getattr(node, "end_lineno", node.lineno),
            is_async=isinstance(node, ast.AsyncFunctionDef),
            docstring=ast.get_docstring(node),
            parameters=self._parse_params(node.args),
            return_type=self._unparse(node.returns),
        )

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        bases = [self._unparse(b) for b in node.bases if self._unparse(b)]
        cls = ClassSymbol(
            name=node.name,
            line_start=node.lineno,
            line_end=getattr(node, "end_lineno", node.lineno),
            docstring=ast.get_docstring(node),
            base_classes=[b for b in bases if b is not None],
        )

        previous_class = self._current_class
        self._current_class = cls

        # Collect methods inside class
        for item in node.body:
            if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                cls.methods.append(self._parse_function(item))

        self.classes.append(cls)
        self._current_class = previous_class

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        if self._current_class is None:
            self.functions.append(self._parse_function(node))
        self.generic_visit(node)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        if self._current_class is None:
            self.functions.append(self._parse_function(node))
        self.generic_visit(node)


def parse_python_file(file_path: str, source_code: str) -> FileParsedManifest:
    """Parses a Python file safely using AST without executing it."""
    loc = len(source_code.splitlines())
    try:
        tree = ast.parse(source_code, filename=file_path)
    except SyntaxError as e:
        return FileParsedManifest(
            file_path=file_path,
            language="python",
            raw_loc=loc,
            parse_error=f"SyntaxError at line {e.lineno}: {e.msg}",
        )
    except Exception as e:
        return FileParsedManifest(
            file_path=file_path,
            language="python",
            raw_loc=loc,
            parse_error=str(e),
        )

    extractor = ASTExtractor(file_path, source_code)
    extractor.visit(tree)

    return FileParsedManifest(
        file_path=file_path,
        language="python",
        imports=extractor.imports,
        classes=extractor.classes,
        functions=extractor.functions,
        raw_loc=loc,
    )