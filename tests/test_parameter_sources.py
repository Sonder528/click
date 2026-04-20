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

    def test_get_parameter_info(self, runner):
        """Test get_parameter_info returns detailed parameter info."""

        @click.command()
        @click.option("--name", default="test_value")
        @click.pass_context
        def cli(ctx, name):
            info = ctx.get_parameter_info("name")
            assert info is not None
            assert info["name"] == "name"
            assert info["value"] == "test_value"
            assert info["source"] == ParameterSource.DEFAULT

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

    def test_get_all_parameter_info(self, runner):
        """Test get_all_parameter_info returns all parameters with info."""

        @click.command()
        @click.option("--name", default="test")
        @click.option("--count", default=5, type=int)
        @click.pass_context
        def cli(ctx, name, count):
            all_info = ctx.get_all_parameter_info()
            assert len(all_info) == 2
            names = [info["name"] for info in all_info]
            assert "name" in names
            assert "count" in all_info[0]["command"] or "count" in all_info[1]["command"]

        result = runner.invoke(cli, [])
        assert result.exit_code == 0


class TestFormatParameterSources:
    """Test format_parameter_sources method."""

    def test_format_basic(self, runner):
        """Test basic formatting of parameter sources."""

        @click.command()
        @click.option("--name", default="World")
        @click.pass_context
        def cli(ctx, name):
            output = ctx.format_parameter_sources()
            assert "Parameter Source Information" in output
            assert "name" in output
            assert "World" in output
            assert "Default Value" in output

        result = runner.invoke(cli, [])
        assert result.exit_code == 0

    def test_format_with_cli_args(self, runner):
        """Test formatting with command line arguments."""

        @click.command()
        @click.option("--name", default="World")
        @click.pass_context
        def cli(ctx, name):
            output = ctx.format_parameter_sources()
            assert "Command Line" in output

        result = runner.invoke(cli, ["--name", "Alice"])
        assert result.exit_code == 0

    def test_format_no_params(self):
        """Test formatting when no parameters are present."""
        cmd = click.Command("test")
        ctx = click.Context(cmd)
        output = ctx.format_parameter_sources()
        assert "No parameters found" in output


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


class TestNestedCommands:
    """Test parameter source tracking with nested commands."""

    def test_nested_commands_format(self, runner):
        """Test that nested commands show all parameter sources."""

        @click.group()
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
            assert "greet" in output

        result = runner.invoke(cli, ["--verbose", "greet", "--name", "Alice"])
        assert result.exit_code == 0

    def test_nested_commands_with_show_params(self, runner):
        """Test show_params_option with nested commands."""

        @click.group()
        @click.option("--verbose", is_flag=True)
        @click.show_params_option()
        def cli(verbose):
            pass

        @cli.command()
        @click.option("--name", default="World")
        def greet(name):
            pass

        result = runner.invoke(cli, ["--verbose", "greet", "--name", "Alice", "--show-params"])
        assert result.exit_code == 0
        assert "verbose" in result.output
        assert "name" in result.output
        assert "Alice" in result.output


class TestVariousParameterTypes:
    """Test parameter source tracking with various parameter types."""

    def test_multiple_option(self, runner):
        """Test multiple option parameter source tracking."""

        @click.command()
        @click.option("--item", multiple=True, default=["a", "b"])
        @click.pass_context
        def cli(ctx, item):
            info = ctx.get_parameter_info("item")
            assert info is not None
            assert info["source"] == ParameterSource.DEFAULT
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

    def test_flag_option(self, runner):
        """Test flag parameter source tracking."""

        @click.command()
        @click.option("--verbose/--no-verbose", default=False)
        @click.pass_context
        def cli(ctx, verbose):
            info = ctx.get_parameter_info("verbose")
            assert info is not None
            assert info["source"] == ParameterSource.DEFAULT
            assert verbose is False

        result = runner.invoke(cli, [])
        assert result.exit_code == 0

    def test_flag_option_cli(self, runner):
        """Test flag from command line."""

        @click.command()
        @click.option("--verbose/--no-verbose", default=False)
        @click.pass_context
        def cli(ctx, verbose):
            info = ctx.get_parameter_info("verbose")
            assert info is not None
            assert info["source"] == ParameterSource.COMMANDLINE
            assert verbose is True

        result = runner.invoke(cli, ["--verbose"])
        assert result.exit_code == 0

    def test_argument(self, runner):
        """Test argument parameter source tracking."""

        @click.command()
        @click.argument("name", default="World")
        @click.pass_context
        def cli(ctx, name):
            info = ctx.get_parameter_info("name")
            assert info is not None
            assert info["source"] == ParameterSource.DEFAULT

        result = runner.invoke(cli, [])
        assert result.exit_code == 0

    def test_argument_cli(self, runner):
        """Test argument from command line."""

        @click.command()
        @click.argument("name")
        @click.pass_context
        def cli(ctx, name):
            info = ctx.get_parameter_info("name")
            assert info is not None
            assert info["source"] == ParameterSource.COMMANDLINE

        result = runner.invoke(cli, ["Alice"])
        assert result.exit_code == 0

    def test_count_option(self, runner):
        """Test count parameter source tracking."""

        @click.command()
        @click.option("-v", "--verbose", count=True)
        @click.pass_context
        def cli(ctx, verbose):
            info = ctx.get_parameter_info("verbose")
            assert info is not None
            if verbose == 0:
                assert info["source"] == ParameterSource.DEFAULT
            else:
                assert info["source"] == ParameterSource.COMMANDLINE

        result = runner.invoke(cli, ["-v", "-v"])
        assert result.exit_code == 0

    def test_choice_option(self, runner):
        """Test choice parameter source tracking."""

        @click.command()
        @click.option("--color", type=click.Choice(["red", "green", "blue"]), default="red")
        @click.pass_context
        def cli(ctx, color):
            info = ctx.get_parameter_info("color")
            assert info is not None
            assert info["source"] == ParameterSource.DEFAULT

        result = runner.invoke(cli, [])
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


class TestComplexScenarios:
    """Test complex scenarios with parameter source tracking."""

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

        result = runner.invoke(cli, ["--verbose", "greet", "--name", "Alice", "repeat"])
        assert result.exit_code == 0

    def test_nargs_option(self, runner):
        """Test parameter source tracking with nargs > 1."""

        @click.command()
        @click.option("--point", nargs=2, type=int, default=(0, 0))
        @click.pass_context
        def cli(ctx, point):
            info = ctx.get_parameter_info("point")
            assert info is not None
            assert info["source"] == ParameterSource.DEFAULT
            assert point == (0, 0)

        result = runner.invoke(cli, [])
        assert result.exit_code == 0

    def test_nargs_option_cli(self, runner):
        """Test nargs option from command line."""

        @click.command()
        @click.option("--point", nargs=2, type=int)
        @click.pass_context
        def cli(ctx, point):
            info = ctx.get_parameter_info("point")
            assert info is not None
            assert info["source"] == ParameterSource.COMMANDLINE
            assert point == (10, 20)

        result = runner.invoke(cli, ["--point", "10", "20"])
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
