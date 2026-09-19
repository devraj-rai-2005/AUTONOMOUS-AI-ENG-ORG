import tempfile
from pathlib import Path
import git
import pytest
from app.tools.base import ToolExecutionContext, WorkspaceSecurityError
from app.tools.file_tools import ApplyPatchTool, ListDirectoryTool, ReadFileTool, WriteFileTool
from app.tools.git_tools import GitCommitTool, GitCreateBranchTool, GitDiffTool, GitStatusTool
from app.tools.permissions import ToolRegistry


@pytest.fixture
def workspace_env():
    with tempfile.TemporaryDirectory() as tmp_dir:
        ws = Path(tmp_dir)
        # Initialize Git repo
        repo = git.Repo.init(ws)
        # Create initial commit to establish HEAD
        readme = ws / "README.md"
        readme.write_text("# Test Repo\n", encoding="utf-8")
        repo.index.add(["README.md"])
        author = git.Actor("Init Bot", "init@test.com")
        repo.index.commit("Initial commit", author=author, committer=author)

        ctx = ToolExecutionContext(task_id="test-task", workspace_root=ws)
        yield ctx, ws, repo


def test_path_traversal_prevention(workspace_env):
    ctx, _, _ = workspace_env
    reader = ReadFileTool(context=ctx)

    # Attempt directory traversal outside root
    with pytest.raises(WorkspaceSecurityError):
        ctx.resolve_safe_path("../../../../etc/passwd")

    # Attempt via relative paths with trickery
    with pytest.raises(WorkspaceSecurityError):
        ctx.resolve_safe_path("foo/../../../../secret.txt")


def test_file_read_write_patch_lifecycle(workspace_env):
    ctx, _, _ = workspace_env
    writer = WriteFileTool(context=ctx)
    reader = ReadFileTool(context=ctx)
    patcher = ApplyPatchTool(context=ctx)

    # 1. Write file
    write_res = writer._run(file_path="src/main.py", content="def add(a, b):\n    return a - b\n")
    assert "Successfully created 'src/main.py'" in write_res

    # 2. Read file
    content = reader._run(file_path="src/main.py")
    assert "return a - b" in content

    # 3. Patch file (fix bug)
    patch_res = patcher._run(
        file_path="src/main.py",
        target_snippet="return a - b",
        replacement_snippet="return a + b",
    )
    assert "Successfully patched 'src/main.py'" in patch_res
    assert "+    return a + b" in patch_res

    # 4. Confirm patch was written
    updated_content = reader._run(file_path="src/main.py")
    assert "return a + b" in updated_content


def test_git_porcelain_operations(workspace_env):
    ctx, _, repo = workspace_env
    branch_tool = GitCreateBranchTool(context=ctx)
    commit_tool = GitCommitTool(context=ctx)
    status_tool = GitStatusTool(context=ctx)
    diff_tool = GitDiffTool(context=ctx)

    # 1. Create and checkout branch
    branch_res = branch_tool._run(branch_name="feature/login")
    assert "Switched to new branch 'feature/login'" in branch_res
    assert repo.active_branch.name == "feature/login"

    # 2. Introduce file change
    (ctx.workspace_root / "auth.py").write_text("TOKEN = 'xyz'\n", encoding="utf-8")

    # 3. Inspect status
    status_res = status_tool._run()
    assert "Untracked files: 1 files (auth.py)" in status_res

    # 4. Commit change
    commit_res = commit_tool._run(message="feat: add auth module", stage_all=True)
    assert "Successfully created commit" in commit_res

    # 5. Diff should now be clean against HEAD
    diff_res = diff_tool._run(staged=False)
    assert diff_res == "(no changes)"


def test_role_permission_matrix(workspace_env):
    ctx, _, _ = workspace_env
    registry = ToolRegistry(context=ctx)

    # Developer has write and patch, but no branch or commit tools
    dev_tools = {t.name for t in registry.get_tools_for_role("software_developer")}
    assert "write_file" in dev_tools
    assert "apply_patch" in dev_tools
    assert "git_create_branch" not in dev_tools
    assert "git_commit" not in dev_tools

    # Architect has read access, but zero write or patch tools
    arch_tools = {t.name for t in registry.get_tools_for_role("software_architect")}
    assert "read_file" in arch_tools
    assert "write_file" not in arch_tools
    assert "apply_patch" not in arch_tools

    # Release Engineer has commit tools, but zero direct file write tools
    rel_tools = {t.name for t in registry.get_tools_for_role("release_engineer")}
    assert "git_commit" in rel_tools
    assert "write_file" not in rel_tools