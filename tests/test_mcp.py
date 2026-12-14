"""Verify FastMCP exposes objects to clients, including on failed checks."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

SERVER = Path(__file__).resolve().parents[1] / "mcp" / "kicad-quality" / "server.py"


class TransportTests(unittest.IsolatedAsyncioTestCase):
    async def test_structured_content(self):
        calls = {
            "quality_doctor": {},
            "quality_requirements": {},
            "quality_fingerprint": {"paths": ["input.txt"]},
            "quality_audit_geometry": {"manifest_path": "input.txt"},
            "quality_run_erc": {"schematic_path": "missing.kicad_sch"},
            "quality_run_drc": {"pcb_path": "missing.kicad_pcb"},
        }
        with tempfile.TemporaryDirectory() as root:
            Path(root, "input.txt").write_text("{}", encoding="utf-8")
            params = StdioServerParameters(
                command=sys.executable,
                args=[str(SERVER), "--root", root, "--cli", "missing-kicad-cli"],
                env={"PYTHONPATH": os.environ.get("PYTHONPATH", "")},
            )
            async with stdio_client(params) as (reader, writer):
                async with ClientSession(reader, writer) as session:
                    await session.initialize()
                    tools = {tool.name: tool for tool in (await session.list_tools()).tools}
                    for name, args in calls.items():
                        with self.subTest(tool=name):
                            self.assertIsNotNone(tools[name].outputSchema)
                            response = await session.call_tool(name, args)
                            self.assertFalse(response.isError)
                            self.assertIsInstance(response.structuredContent, dict)
                            self.assertEqual(response.structuredContent,
                                             json.loads(response.content[0].text))
