import asyncio
import os
import shutil
import sys
from importlib.metadata import distributions
from importlib.resources import as_file, files
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mindor.core.compose.requirement import RequirementCollector
from mindor.core.foundation.package.installer import (
    is_requirement_satisfied,
    parse_requirement,
)
from mindor.dsl.loader import load_compose_config

SERVER_COMMAND = shutil.which(
    "media-downloader-mcp", path=str(Path(sys.executable).parent)
)


async def list_tools(download_directory: Path) -> dict:
    parameters = StdioServerParameters(
        command=SERVER_COMMAND,
        env={**os.environ, "MEDIA_DOWNLOAD_DIRECTORY": str(download_directory)},
    )

    async with (
        stdio_client(parameters) as (read_stream, write_stream),
        ClientSession(read_stream, write_stream) as session,
    ):
        await session.initialize()
        listing = await session.list_tools()

    return {tool.name: tool.inputSchema["properties"].keys() for tool in listing.tools}


def installed_packages() -> set[str]:
    return {distribution.metadata["Name"].lower() for distribution in distributions()}


def test_server_exposes_download_tools(tmp_path: Path) -> None:
    assert SERVER_COMMAND, (
        "media-downloader-mcp is not installed in the test environment"
    )

    packages_before = installed_packages()
    tools = asyncio.run(asyncio.wait_for(list_tools(tmp_path), timeout=120))
    added_packages = installed_packages() - packages_before

    assert not added_packages, (
        f"Declare these packages in pyproject.toml: {sorted(added_packages)}, "
        "then run `uv sync` to remove them from the virtualenv before rerunning"
    )
    assert {"download_media", "fetch_subtitles"} <= tools.keys()
    assert {"url", "format"} <= tools["download_media"]
    assert {"url", "language"} <= tools["fetch_subtitles"]


def test_driver_requirements_are_declared() -> None:
    with as_file(files("media_downloader_mcp") / "model-compose.yml") as compose_file:
        config = load_compose_config(".", [compose_file], {})

    requirements = [
        requirement
        for group in RequirementCollector(config).collect().values()
        for requirement in group
    ]
    missing = []

    for requirement in requirements:
        package_spec, _, repository = requirement.spec.partition("@")
        parsed = parse_requirement(package_spec)

        if not parsed or not is_requirement_satisfied(parsed, repository or None):
            missing.append(requirement.spec)

    assert requirements
    assert not missing, f"Declare these driver packages in pyproject.toml: {missing}"
