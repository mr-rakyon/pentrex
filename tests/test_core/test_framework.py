import pytest
from pentrex.models.enums import EnvironmentMode, CommandStatus, ToolCategory
from pentrex.models.result import CommandResult, ToolInfo
from pentrex.core.environment import EnvironmentManager


class TestEnums:
    def test_environment_mode_values(self):
        assert len(EnvironmentMode) == 4
        assert EnvironmentMode.GLOBAL.value == 1
        assert EnvironmentMode.RECONNAISSANCE.name == "RECONNAISSANCE"

    def test_command_status_values(self):
        assert CommandStatus.SUCCESS.value == 1
        assert CommandStatus.ERROR.value == 2

    def test_tool_category_values(self):
        assert ToolCategory.RECON.value == "Reconnaissance"


class TestCommandResult:
    def test_success_result_bool(self):
        result = CommandResult(CommandStatus.SUCCESS, "OK")
        assert bool(result) is True

    def test_error_result_bool(self):
        result = CommandResult(CommandStatus.ERROR, "Error")
        assert bool(result) is False

    def test_result_timestamp(self):
        result = CommandResult(CommandStatus.SUCCESS, "OK")
        assert result.timestamp is not None


class TestEnvironmentManager:
    def setup_method(self):
        self.env_mgr = EnvironmentManager()

    def test_environments_loaded(self):
        envs = self.env_mgr.list_all()
        assert len(envs) == 3
        assert "reconnaissance" in envs
        assert "source_review" in envs
        assert "plugins" in envs

    def test_enter_valid_env(self):
        assert self.env_mgr.enter("reconnaissance") is True
        assert self.env_mgr.current is not None

    def test_enter_invalid_env(self):
        assert self.env_mgr.enter("nonexistent") is False

    def test_leave_env(self):
        self.env_mgr.enter("reconnaissance")
        assert self.env_mgr.leave() is True
        assert self.env_mgr.current is None

    def test_get_tools_for_current(self):
        self.env_mgr.enter("reconnaissance")
        tools = self.env_mgr.get_tools_for_current()
        assert len(tools) > 0


class TestToolInfo:
    def test_tool_info_defaults(self):
        tool = ToolInfo(name="Test", description="Test tool", command="test", category=ToolCategory.UTILITY)
        assert tool.version == "1.0.0"
        assert tool.enabled is True
        assert tool.requires_root is False
