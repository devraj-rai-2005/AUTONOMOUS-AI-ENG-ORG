import difflib
import os
from pathlib import Path
from typing import List, Optional, Type
from pydantic import BaseModel, Field
from app.tools.base import BaseEngineeringTool


# --- Schemas ---

class ReadFileInput(BaseModel):
    file_path: str = Field(..., description="Relative path of the file to read inside the repository.")
    start_line: Optional[int] = Field(None, description="Optional 1-based start line number to read.")
    end_line: Optional[int] = Field(None, description="Optional 1-based end line number to read.")


class WriteFileInput(BaseModel):
    file_path: str = Field(..., description="Relative path of the file to write inside the repository.")
    content: str = Field(..., description="Full content to write to the file.")


class ApplyPatchInput(BaseModel):
    file_path: str = Field(..., description="Relative path of the file to patch.")
    target_snippet: str = Field(..., description="Exact code snippet currently in the file that must be replaced.")
    replacement_snippet: str = Field(..., description="The replacement code snippet.")


class ListDirectoryInput(BaseModel):
    directory_path: str = Field(".", description="Relative directory path to inspect (defaults to workspace root).")
    recursive: bool = Field(False, description="Whether to recursively list directory contents.")


# --- Tools ---

class ReadFileTool(BaseEngineeringTool):
    name: str = "read_file"
    description: str = "Safely reads content from a file within the repository, with optional line range boundaries."
    args_schema: Type[BaseModel] = ReadFileInput

    def _run(self, file_path: str, start_line: Optional[int] = None, end_line: Optional[int] = None) -> str:
        try:
            safe_path = self.context.resolve_safe_path(file_path)
            if not safe_path.exists():
                return f"Error: File '{file_path}' does not exist."
            if not safe_path.is_file():
                return f"Error: Path '{file_path}' is a directory, not a file."

            lines = safe_path.read_text(encoding="utf-8", errors="replace").splitlines(keepends=True)
            total_lines = len(lines)

            s = max(1, start_line) if start_line is not None else 1
            e = min(total_lines, end_line) if end_line is not None else total_lines

            if s > total_lines:
                return f"Error: Start line {s} exceeds total line count ({total_lines})."

            selected = lines[s - 1 : e]
            return "".join(selected)
        except Exception as ex:
            return f"Error reading file '{file_path}': {str(ex)}"


class WriteFileTool(BaseEngineeringTool):
    name: str = "write_file"
    description: str = "Creates a new file or completely overwrites an existing file with verified directory creation."
    args_schema: Type[BaseModel] = WriteFileInput

    def _run(self, file_path: str, content: str) -> str:
        try:
            safe_path = self.context.resolve_safe_path(file_path)
            safe_path.parent.mkdir(parents=True, exist_ok=True)

            old_content = ""
            if safe_path.exists():
                old_content = safe_path.read_text(encoding="utf-8", errors="replace")

            safe_path.write_text(content, encoding="utf-8")

            # Generate unified diff for observability
            diff = "".join(
                difflib.unified_diff(
                    old_content.splitlines(keepends=True),
                    content.splitlines(keepends=True),
                    fromfile=f"a/{file_path}",
                    tofile=f"b/{file_path}",
                )
            )

            status = "overwritten" if old_content else "created"
            return f"Successfully {status} '{file_path}'. Diff:\n{diff if diff else '(no content changes)'}"
        except Exception as ex:
            return f"Error writing file '{file_path}': {str(ex)}"


class ApplyPatchTool(BaseEngineeringTool):
    name: str = "apply_patch"
    description: str = "Applies a surgical replacement to an exact matching block of code in a file."
    args_schema: Type[BaseModel] = ApplyPatchInput

    def _run(self, file_path: str, target_snippet: str, replacement_snippet: str) -> str:
        try:
            safe_path = self.context.resolve_safe_path(file_path)
            if not safe_path.exists():
                return f"Error: File '{file_path}' does not exist."

            content = safe_path.read_text(encoding="utf-8", errors="replace")
            matches = content.count(target_snippet)

            if matches == 0:
                return f"Error: Target snippet not found in '{file_path}'. Patch aborted."
            if matches > 1:
                return f"Error: Target snippet matched {matches} locations in '{file_path}'. Ambiguous target; patch aborted."

            new_content = content.replace(target_snippet, replacement_snippet, 1)
            safe_path.write_text(new_content, encoding="utf-8")

            diff = "".join(
                difflib.unified_diff(
                    content.splitlines(keepends=True),
                    new_content.splitlines(keepends=True),
                    fromfile=f"a/{file_path}",
                    tofile=f"b/{file_path}",
                )
            )
            return f"Successfully patched '{file_path}'. Diff:\n{diff}"
        except Exception as ex:
            return f"Error applying patch to '{file_path}': {str(ex)}"


class ListDirectoryTool(BaseEngineeringTool):
    name: str = "list_directory"
    description: str = "Lists files and subdirectories within a permitted workspace folder."
    args_schema: Type[BaseModel] = ListDirectoryInput

    def _run(self, directory_path: str = ".", recursive: bool = False) -> str:
        try:
            safe_dir = self.context.resolve_safe_path(directory_path)
            if not safe_dir.exists():
                return f"Error: Directory '{directory_path}' does not exist."
            if not safe_dir.is_dir():
                return f"Error: Path '{directory_path}' is not a directory."

            entries = []
            if recursive:
                for root, _, files in os.walk(safe_dir):
                    rel_root = Path(root).relative_to(self.context.workspace_root)
                    for f in files:
                        entries.append(str(rel_root / f))
            else:
                for item in sorted(safe_dir.iterdir()):
                    rel_item = item.relative_to(self.context.workspace_root)
                    suffix = "/" if item.is_dir() else ""
                    entries.append(f"{rel_item}{suffix}")

            return "\n".join(entries) if entries else "(empty directory)"
        except Exception as ex:
            return f"Error listing directory '{directory_path}': {str(ex)}"