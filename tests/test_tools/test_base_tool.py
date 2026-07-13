import pytest
from pentrex.tools.base import BaseTool, ToolMeta, ToolResult
from pentrex.models.enums import ToolCategory


class ConcreteTool(BaseTool):
    def _get_meta(self) -> ToolMeta:
        return ToolMeta(
            name="ConcreteTest",
            description="A test tool",
            command="test",
            category=ToolCategory.UTILITY,
        )

    def execute(self, args):
        return ToolResult(success=True, message="Executed")


class TestBaseTool:
    def test_tool_meta(self):
        tool = ConcreteTool()
        assert tool.meta.name == "ConcreteTest"
        assert tool.meta.command == "test"

    def test_execute(self):
        tool = ConcreteTool()
        result = tool.execute([])
        assert result.success is True
        assert result.message == "Executed"

    def test_get_help(self):
        tool = ConcreteTool()
        help_text = tool.get_help()
        assert "ConcreteTest" in help_text
        assert "test tool" in help_text

    def test_tool_result_conversion(self):
        result = ToolResult(success=True, message="OK", data=[1, 2, 3])
        cmd_result = result.to_command_result()
        assert cmd_result.status.name == "SUCCESS"
        assert cmd_result.data == [1, 2, 3]
