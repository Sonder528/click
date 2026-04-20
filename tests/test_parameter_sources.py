import pytest

import click
from click import ParameterSource
from click.testing import CliRunner


@pytest.fixture
def runner():
    return CliRunner()


class TestParameterSourceMethods:
    """Test the new parameter source methods on Context."""

    def test_get_parameter_sources(self, runner):
        """Test get_parameter_sources returns all parameter sources."""

        @click.command()
        @click.option("--name", default="default_name")
        @click.option("--count", default=42, type=int)
        @click.pass_context
        def cli(ctx, name, count):
            sources = ctx.get_parameter_sources()
            assert "name" in sources
            assert "count" in sources
            assert sources["name"] == ParameterSource.DEFAULT
            assert sources["count"] == ParameterSource.DEFAULT

        result = runner.invoke(cli, [])
        assert result.exit_code == 0

    def test_get_parameter_sources_with_cli_args(self, runner):
        """Test get_parameter_sources with command line arguments."""

        @click.command()
        @click.option("--name", default="default_name")
        @click.pass_context
        def cli(ctx, name):
            sources = ctx.get_parameter_sources()
            assert sources["name"] == ParameterSource.COMMANDLINE

        result = runner.invoke(cli, ["--name", "cli_name"])
        assert result.exit_code == 0


class TestGetParameterInfo:
    """Test get_parameter_info method with detailed information."""

    def test_get_parameter_info_basic(self, runner):
        """Test get_parameter_info returns detailed parameter info."""

        @click.command()
        @click.option("--name", "-n", default="test_value")
        @click.pass_context
        def cli(ctx, name):
            info = ctx.get_parameter_info("name")
            assert info is not None
            assert info["name"] == "name"
            assert info["value"] == "test_value"
            assert info["source"] == ParameterSource.DEFAULT
            assert info["type"] == "option"
            assert info["is_flag"] is False
            assert "--name" in info["opts"]
            assert "-n" in info["opts"]
            assert info["hidden"] is False

        result = runner.invoke(cli, [])
        assert result.exit_code == 0

    def test_get_parameter_info_flag(self, runner):
        """Test get_parameter_info for a flag option."""

        @click.command()
        @click.option("--verbose/--no-verbose", "-v/-V", default=False)
        @click.pass_context
        def cli(ctx, verbose):
            info = ctx.get_parameter_info("verbose")
            assert info is not None
            assert info["type"] == "option"
            assert info["is_flag"] is True
            assert "--verbose" in info["opts"]
            assert "--no-verbose" in info["opts"]
            assert "-v" in info["opts"]
            assert "-V" in info["opts"]

        result = runner.invoke(cli, ["--verbose"])
        assert result.exit_code == 0

    def test_get_parameter_info_argument(self, runner):
        """Test get_parameter_info for an argument."""

        @click.command()
        @click.argument("name", default="World")
        @click.pass_context
        def cli(ctx, name):
            info = ctx.get_parameter_info("name")
            assert info is not None
            assert info["type"] == "argument"
            assert info["is_flag"] is False
            assert info["opts"] == []

        result = runner.invoke(cli, [])
        assert result.exit_code == 0

    def test_get_parameter_info_nonexistent(self, runner):
        """Test get_parameter_info returns None for nonexistent parameter."""

        @click.command()
        @click.option("--name", default="test")
        @click.pass_context
        def cli(ctx, name):
            info = ctx.get_parameter_info("nonexistent")
            assert info is None

        result = runner.invoke(cli, [])
        assert result.exit_code == 0


class TestHiddenParameterFiltering:
    """Test that hidden parameters are properly filtered."""

    def test_hidden_option_not_in_output(self, runner):
        """Test that hidden options are not shown in output by default."""

        @click.command()
        @click.option("--name", default="visible")
        @click.option("--secret", default="hidden", hidden=True)
        @click.pass_context
        def cli(ctx, name, secret):
            info = ctx.get_all_parameter_info(include_hidden=False)
            names = [p["name"] for p in info]
            assert "name" in names
            assert "secret" not in names

            info_all = ctx.get_all_parameter_info(include_hidden=True)
            names_all = [p["name"] for p in info_all]
            assert "name" in names_all
            assert "secret" in names_all

        result = runner.invoke(cli, [])
        assert result.exit_code == 0

    def test_hidden_option_in_get_parameter_info(self, runner):
        """Test that get_parameter_info still returns info for hidden params."""

        @click.command()
        @click.option("--secret", default="hidden", hidden=True)
        @click.pass_context
        def cli(ctx, secret):
            info = ctx.get_parameter_info("secret")
            assert info is not None
            assert info["name"] == "secret"
            assert info["hidden"] is True

        result = runner.invoke(cli, [])
        assert result.exit_code == 0

    def test_format_parameter_sources_excludes_hidden(self, runner):
        """Test that format_parameter_sources excludes hidden options by default."""

        @click.command()
        @click.option("--name", default="visible")
        @click.option("--secret", default="hidden", hidden=True)
        @click.pass_context
        def cli(ctx, name, secret):
            output = ctx.format_parameter_sources(include_hidden=False)
            assert "name" in output
            assert "secret" not in output

            output_all = ctx.format_parameter_sources(include_hidden=True)
            assert "name" in output_all
            assert "secret" in output_all

        result = runner.invoke(cli, [])
        assert result.exit_code == 0

    def test_show_params_option_excludes_hidden(self, runner):
        """Test that show_params_option excludes hidden options by default."""

        @click.command()
        @click.option("--name", default="visible")
        @click.option("--secret", default="hidden", hidden=True)
        @click.show_params_option()
        def cli(name, secret):
            pass

        result = runner.invoke(cli, ["--show-params"])
        assert result.exit_code == 0
        assert "name" in result.output
        assert "secret" not in result.output


class TestNestedCommandsHierarchy:
    """Test nested commands display with proper hierarchy (root to child)."""

    def test_context_hierarchy_order(self, runner):
        """Test that _get_context_hierarchy returns root first."""

        @click.group()
        @click.option("--verbose", is_flag=True)
        @click.pass_context
        def cli(ctx, verbose):
            pass

        @cli.group()
        @click.option("--config", default="default.cfg")
        @click.pass_context
        def sub(ctx, config):
            pass

        @sub.command()
        @click.option("--name", default="test")
        @click.pass_context
        def action(ctx, name):
            hierarchy = ctx._get_context_hierarchy()
            assert len(hierarchy) == 3
            assert hierarchy[0].command.name == "cli"
            assert hierarchy[1].command.name == "sub"
            assert hierarchy[2].command.name == "action"

        result = runner.invoke(cli, ["--verbose", "sub", "--config", "test.cfg", "action"])
        assert result.exit_code == 0

    def test_format_parameter_sources_nested_order(self, runner):
        """Test that nested commands are displayed from root to child."""

        @click.group()
        @click.option("--verbose", is_flag=True)
        def cli(verbose):
            pass

        @cli.command()
        @click.option("--name", default="World")
        @click.pass_context
        def greet(ctx, name):
            output = ctx.format_parameter_sources(include_parents=True)
            cli_idx = output.find("Command: cli")
            greet_idx = output.find("Command: greet")
            assert cli_idx != -1
            assert greet_idx != -1
            assert cli_idx < greet_idx

        result = runner.invoke(cli, ["--verbose", "greet", "--name", "Alice"])
        assert result.exit_code == 0

    def test_format_parameter_sources_nested_visual_hierarchy(self, runner):
        """Test that nested commands have proper visual indentation."""

        @click.group()
        @click.option("--root-opt", default="root_val")
        def cli(root_opt):
            pass

        @cli.command()
        @click.option("--sub-opt", default="sub_val")
        @click.pass_context
        def sub(ctx, sub_opt):
            output = ctx.format_parameter_sources(include_parents=True)
            assert "Command: cli" in output
            assert "Command: sub" in output
            assert "↓" in output

        result = runner.invoke(cli, ["--root-opt", "test", "sub"])
        assert result.exit_code == 0

    def test_include_parents_false(self, runner):
        """Test that include_parents=False only shows current command."""

        @click.group()
        @click.option("--root-opt", default="root_val")
        def cli(root_opt):
            pass

        @cli.command()
        @click.option("--sub-opt", default="sub_val")
        @click.pass_context
        def sub(ctx, sub_opt):
            output_with = ctx.format_parameter_sources(include_parents=True)
            output_without = ctx.format_parameter_sources(include_parents=False)
            assert "root_opt" in output_with
            assert "root_opt" not in output_without
            assert "sub_opt" in output_with
            assert "sub_opt" in output_without

        result = runner.invoke(cli, ["sub"])
        assert result.exit_code == 0


class TestVariousParameterTypes:
    """Test parameter source tracking with various parameter types."""

    def test_multiple_option(self, runner):
        """Test multiple option parameter source tracking."""

        @click.command()
        @click.option("--item", "-i", multiple=True, default=["a", "b"])
        @click.pass_context
        def cli(ctx, item):
            info = ctx.get_parameter_info("item")
            assert info is not None
            assert info["source"] == ParameterSource.DEFAULT
            assert info["type"] == "option"
            assert "-i" in info["opts"]
            assert item == ("a", "b")

        result = runner.invoke(cli, [])
        assert result.exit_code == 0

    def test_multiple_option_cli(self, runner):
        """Test multiple option from command line."""

        @click.command()
        @click.option("--item", multiple=True)
        @click.pass_context
        def cli(ctx, item):
            info = ctx.get_parameter_info("item")
            assert info is not None
            assert info["source"] == ParameterSource.COMMANDLINE

        result = runner.invoke(cli, ["--item", "a", "--item", "b"])
        assert result.exit_code == 0

    def test_count_option(self, runner):
        """Test count parameter source tracking."""

        @click.command()
        @click.option("-v", "--verbose", "-V", count=True)
        @click.pass_context
        def cli(ctx, verbose):
            info = ctx.get_parameter_info("verbose")
            assert info is not None
            assert info["type"] == "option"
            assert "-v" in info["opts"]
            assert "--verbose" in info["opts"]
            assert "-V" in info["opts"]

        result = runner.invoke(cli, ["-v", "-v"])
        assert result.exit_code == 0

    def test_choice_option(self, runner):
        """Test choice parameter source tracking."""

        @click.command()
        @click.option(
            "--color",
            "-c",
            type=click.Choice(["red", "green", "blue"]),
            default="red",
        )
        @click.pass_context
        def cli(ctx, color):
            info = ctx.get_parameter_info("color")
            assert info is not None
            assert info["source"] == ParameterSource.DEFAULT
            assert "-c" in info["opts"]

        result = runner.invoke(cli, [])
        assert result.exit_code == 0

    def test_nargs_option(self, runner):
        """Test parameter source tracking with nargs > 1."""

        @click.command()
        @click.option("--point", "-p", nargs=2, type=int, default=(0, 0))
        @click.pass_context
        def cli(ctx, point):
            info = ctx.get_parameter_info("point")
            assert info is not None
            assert info["source"] == ParameterSource.DEFAULT
            assert "-p" in info["opts"]
            assert point == (0, 0)

        result = runner.invoke(cli, [])
        assert result.exit_code == 0

    def test_tuple_type(self, runner):
        """Test parameter source tracking with Tuple type."""

        @click.command()
        @click.option(
            "--point",
            type=click.Tuple([int, int]),
            default=(0, 0),
        )
        @click.pass_context
        def cli(ctx, point):
            info = ctx.get_parameter_info("point")
            assert info is not None
            assert info["source"] == ParameterSource.DEFAULT

        result = runner.invoke(cli, [])
        assert result.exit_code == 0

    def test_argument_with_default(self, runner):
        """Test argument with default value."""

        @click.command()
        @click.argument("name", default="World")
        @click.pass_context
        def cli(ctx, name):
            info = ctx.get_parameter_info("name")
            assert info is not None
            assert info["type"] == "argument"
            assert info["source"] == ParameterSource.DEFAULT

        result = runner.invoke(cli, [])
        assert result.exit_code == 0

    def test_argument_from_cli(self, runner):
        """Test argument from command line."""

        @click.command()
        @click.argument("name")
        @click.pass_context
        def cli(ctx, name):
            info = ctx.get_parameter_info("name")
            assert info is not None
            assert info["type"] == "argument"
            assert info["source"] == ParameterSource.COMMANDLINE

        result = runner.invoke(cli, ["Alice"])
        assert result.exit_code == 0


class TestEnvironmentVariables:
    """Test parameter source tracking with environment variables."""

    def test_envvar_source(self, runner):
        """Test that environment variables are tracked correctly."""

        @click.command()
        @click.option("--name", envvar="NAME", default="default")
        @click.pass_context
        def cli(ctx, name):
            info = ctx.get_parameter_info("name")
            assert info is not None
            assert info["source"] == ParameterSource.ENVIRONMENT
            assert name == "env_value"

        result = runner.invoke(cli, [], env={"NAME": "env_value"})
        assert result.exit_code == 0

    def test_cli_overrides_envvar(self, runner):
        """Test that command line args override environment variables."""

        @click.command()
        @click.option("--name", envvar="NAME", default="default")
        @click.pass_context
        def cli(ctx, name):
            info = ctx.get_parameter_info("name")
            assert info is not None
            assert info["source"] == ParameterSource.COMMANDLINE
            assert name == "cli_value"

        result = runner.invoke(cli, ["--name", "cli_value"], env={"NAME": "env_value"})
        assert result.exit_code == 0


class TestDefaultMap:
    """Test parameter source tracking with default_map."""

    def test_default_map_source(self, runner):
        """Test that default_map values are tracked correctly."""

        @click.command()
        @click.option("--name", default="default")
        @click.pass_context
        def cli(ctx, name):
            info = ctx.get_parameter_info("name")
            assert info is not None
            assert info["source"] == ParameterSource.DEFAULT_MAP
            assert name == "map_value"

        result = runner.invoke(cli, [], default_map={"name": "map_value"})
        assert result.exit_code == 0

    def test_cli_overrides_default_map(self, runner):
        """Test that command line args override default_map."""

        @click.command()
        @click.option("--name", default="default")
        @click.pass_context
        def cli(ctx, name):
            info = ctx.get_parameter_info("name")
            assert info is not None
            assert info["source"] == ParameterSource.COMMANDLINE
            assert name == "cli_value"

        result = runner.invoke(
            cli, ["--name", "cli_value"], default_map={"name": "map_value"}
        )
        assert result.exit_code == 0


class TestShowParamsOption:
    """Test the show_params_option decorator."""

    def test_show_params_option_basic(self, runner):
        """Test basic usage of show_params_option."""

        @click.command()
        @click.option("--name", default="World")
        @click.show_params_option()
        def cli(name):
            pass

        result = runner.invoke(cli, ["--show-params"])
        assert result.exit_code == 0
        assert "Parameter Source Information" in result.output
        assert "name" in result.output
        assert "Default Value" in result.output

    def test_show_params_option_with_cli_args(self, runner):
        """Test show_params_option with command line arguments."""

        @click.command()
        @click.option("--name", default="World")
        @click.show_params_option()
        def cli(name):
            pass

        result = runner.invoke(cli, ["--name", "Alice", "--show-params"])
        assert result.exit_code == 0
        assert "Alice" in result.output
        assert "Command Line" in result.output

    def test_show_params_option_custom_name(self, runner):
        """Test show_params_option with custom option name."""

        @click.command()
        @click.option("--name", default="World")
        @click.show_params_option("--debug-params")
        def cli(name):
            pass

        result = runner.invoke(cli, ["--debug-params"])
        assert result.exit_code == 0
        assert "Parameter Source Information" in result.output

    def test_show_params_option_help(self, runner):
        """Test that show_params_option appears in help."""

        @click.command()
        @click.option("--name", default="World")
        @click.show_params_option()
        def cli(name):
            pass

        result = runner.invoke(cli, ["--help"])
        assert result.exit_code == 0
        assert "--show-params" in result.output
        assert "Show detailed parameter information" in result.output

    def test_show_params_option_with_nested_commands(self, runner):
        """Test show_params_option with nested commands shows all levels."""

        @click.group()
        @click.option("--verbose", is_flag=True)
        @click.show_params_option()
        def cli(verbose):
            pass

        @cli.command()
        @click.option("--name", default="World")
        def greet(name):
            pass

        result = runner.invoke(
            cli, ["--verbose", "greet", "--name", "Alice", "--show-params"]
        )
        assert result.exit_code == 0
        assert "verbose" in result.output
        assert "name" in result.output
        assert "Alice" in result.output
        assert "Command: cli" in result.output
        assert "Command: greet" in result.output


class TestFormatOutput:
    """Test the formatted output of parameter sources."""

    def test_format_no_params(self):
        """Test formatting when no parameters are present."""
        cmd = click.Command("test")
        ctx = click.Context(cmd)
        output = ctx.format_parameter_sources()
        assert "No parameters found" in output

    def test_format_with_source_legend(self, runner):
        """Test that output includes source legend."""

        @click.command()
        @click.option("--name", default="test")
        @click.pass_context
        def cli(ctx, name):
            output = ctx.format_parameter_sources()
            assert "Sources:" in output
            assert "Command Line" in output
            assert "Environment Variable" in output
            assert "Default Value" in output
            assert "Default Map" in output
            assert "Interactive Prompt" in output

        result = runner.invoke(cli, [])
        assert result.exit_code == 0

    def test_format_shows_parameter_type(self, runner):
        """Test that output shows parameter type (option/argument/flag)."""

        @click.command()
        @click.option("--name", default="test")
        @click.option("--verbose/--no-verbose", default=False)
        @click.argument("target", default="world")
        @click.pass_context
        def cli(ctx, name, verbose, target):
            output = ctx.format_parameter_sources()
            assert "option" in output.lower()
            assert "flag" in output.lower()
            assert "argument" in output.lower()

        result = runner.invoke(cli, [])
        assert result.exit_code == 0

    def test_format_shows_option_flags(self, runner):
        """Test that output shows option flags (like --name, -n)."""

        @click.command()
        @click.option("--name", "-n", default="test")
        @click.pass_context
        def cli(ctx, name):
            output = ctx.format_parameter_sources()
            assert "--name" in output
            assert "-n" in output

        result = runner.invoke(cli, [])
        assert result.exit_code == 0

    def test_format_shows_secondary_flags(self, runner):
        """Test that output shows secondary flags (like --no-verbose)."""

        @click.command()
        @click.option("--verbose/--no-verbose", default=False)
        @click.pass_context
        def cli(ctx, verbose):
            output = ctx.format_parameter_sources()
            assert "--verbose" in output
            assert "--no-verbose" in output

        result = runner.invoke(cli, [])
        assert result.exit_code == 0

    def test_format_tuple_values(self, runner):
        """Test that tuple values are formatted properly."""

        @click.command()
        @click.option("--item", multiple=True, default=["a", "b"])
        @click.pass_context
        def cli(ctx, item):
            output = ctx.format_parameter_sources()
            assert "(" in output
            assert ")" in output
            assert "a" in output
            assert "b" in output

        result = runner.invoke(cli, [])
        assert result.exit_code == 0

    def test_format_empty_tuple(self, runner):
        """Test that empty tuple values are formatted properly."""

        @click.command()
        @click.option("--item", multiple=True)
        @click.pass_context
        def cli(ctx, item):
            output = ctx.format_parameter_sources()
            assert "()" in output

        result = runner.invoke(cli, [])
        assert result.exit_code == 0


class TestParameterSourceEnum:
    """Test ParameterSource enum is properly exported."""

    def test_parameter_source_exported(self):
        """Test that ParameterSource is accessible from click module."""
        assert hasattr(click, "ParameterSource")
        assert ParameterSource.COMMANDLINE is not None
        assert ParameterSource.ENVIRONMENT is not None
        assert ParameterSource.DEFAULT is not None
        assert ParameterSource.DEFAULT_MAP is not None
        assert ParameterSource.PROMPT is not None

    def test_parameter_source_members(self):
        """Test that ParameterSource has all expected members."""
        members = list(ParameterSource)
        member_names = [m.name for m in members]
        assert "COMMANDLINE" in member_names
        assert "ENVIRONMENT" in member_names
        assert "DEFAULT" in member_names
        assert "DEFAULT_MAP" in member_names
        assert "PROMPT" in member_names


class TestEdgeCases:
    """Test edge cases for parameter source tracking."""

    def test_expose_value_false_not_in_params(self, runner):
        """Test that parameters with expose_value=False are not in params."""

        @click.command()
        @click.option("--name", default="test")
        @click.option(
            "--secret",
            default="hidden",
            expose_value=False,
            callback=lambda ctx, param, value: value,
        )
        @click.pass_context
        def cli(ctx, name):
            info = ctx.get_all_parameter_info()
            names = [p["name"] for p in info]
            assert "name" in names
            assert "secret" not in names
            assert "secret" not in ctx.params

        result = runner.invoke(cli, [])
        assert result.exit_code == 0

    def test_help_option_not_in_output(self, runner):
        """Test that --help option is not shown in parameter output."""

        @click.command()
        @click.option("--name", default="test")
        @click.pass_context
        def cli(ctx, name):
            info = ctx.get_all_parameter_info()
            names = [p["name"] for p in info]
            assert "name" in names
            for n in names:
                assert "help" not in n.lower()

        result = runner.invoke(cli, [])
        assert result.exit_code == 0

    def test_version_option_not_in_output(self, runner):
        """Test that --version option is not shown in parameter output."""

        @click.command()
        @click.option("--name", default="test")
        @click.version_option("1.0.0")
        @click.pass_context
        def cli(ctx, name):
            info = ctx.get_all_parameter_info()
            names = [p["name"] for p in info]
            assert "name" in names
            for n in names:
                assert "version" not in n.lower()

        result = runner.invoke(cli, [])
        assert result.exit_code == 0

    def test_show_params_option_not_in_output(self, runner):
        """Test that --show-params option itself is not shown in output."""

        @click.command()
        @click.option("--name", default="test")
        @click.show_params_option()
        @click.pass_context
        def cli(ctx, name):
            info = ctx.get_all_parameter_info()
            names = [p["name"] for p in info]
            assert "name" in names
            for n in names:
                assert "param" not in n.lower()
                assert "show" not in n.lower()

        result = runner.invoke(cli, [])
        assert result.exit_code == 0

    def test_none_values(self, runner):
        """Test that None values are handled properly."""

        @click.command()
        @click.option("--name", default=None)
        @click.pass_context
        def cli(ctx, name):
            output = ctx.format_parameter_sources()
            assert "None" in output

        result = runner.invoke(cli, [])
        assert result.exit_code == 0

    def test_empty_string_values(self, runner):
        """Test that empty string values are handled properly."""

        @click.command()
        @click.option("--name", default="")
        @click.pass_context
        def cli(ctx, name):
            output = ctx.format_parameter_sources()
            assert "''" in output

        result = runner.invoke(cli, [])
        assert result.exit_code == 0


class TestChainedCommands:
    """Test parameter source tracking with chained commands."""

    def test_chained_commands(self, runner):
        """Test parameter source tracking with chained commands."""

        @click.group(chain=True)
        @click.option("--verbose", is_flag=True)
        @click.pass_context
        def cli(ctx, verbose):
            pass

        @cli.command()
        @click.option("--name", default="World")
        @click.pass_context
        def greet(ctx, name):
            output = ctx.format_parameter_sources(include_parents=True)
            assert "verbose" in output
            assert "name" in output

        @cli.command()
        @click.option("--count", default=1, type=int)
        @click.pass_context
        def repeat(ctx, count):
            output = ctx.format_parameter_sources(include_parents=True)
            assert "verbose" in output
            assert "count" in output

        result = runner.invoke(
            cli, ["--verbose", "greet", "--name", "Alice", "repeat"]
        )
        assert result.exit_code == 0


class TestActualOutputVerification:
    """Test that actual output matches expected patterns."""

    def test_actual_output_format(self, runner):
        """Test the actual formatted output structure."""

        @click.command()
        @click.option("--name", "-n", default="World")
        @click.option("--verbose/--no-verbose", "-v/-V", default=False)
        @click.argument("target", default="everyone")
        @click.pass_context
        def cli(ctx, name, verbose, target):
            ctx.print_parameter_sources()

        result = runner.invoke(cli, ["--name", "Alice", "--verbose", "friend"])
        assert result.exit_code == 0

        output = result.output
        assert "Parameter Source Information" in output
        assert "name" in output
        assert "verbose" in output
        assert "target" in output
        assert "Alice" in output
        assert "friend" in output
        assert "Command Line" in output
        assert "option" in output.lower()
        assert "flag" in output.lower()
        assert "argument" in output.lower()
        assert "--name" in output
        assert "-n" in output
        assert "--verbose" in output
        assert "--no-verbose" in output

    def test_nested_actual_output(self, runner):
        """Test actual output for nested commands."""

        @click.group()
        @click.option("--config", "-c", default="config.yaml")
        def cli(config):
            pass

        @cli.command()
        @click.option("--name", "-n", default="World")
        @click.show_params_option()
        def greet(name):
            pass

        result = runner.invoke(
            cli, ["--config", "my.cfg", "greet", "--name", "Alice", "--show-params"]
        )
        assert result.exit_code == 0

        output = result.output
        assert "Command: cli" in output
        assert "Command: greet" in output
        assert "config" in output
        assert "name" in output
        assert "my.cfg" in output
        assert "Alice" in output
        assert "↓" in output
