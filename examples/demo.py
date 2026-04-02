"""
configsmith — Demo
Run with: python examples/demo.py
"""

import os
import json
import tempfile
from pathlib import Path

from configsmith import ConfigSmith, Field
from configsmith.schema import ConfigValidationError

print("=" * 60)
print("  configsmith Demo")
print("=" * 60)

# ── Setup: write sample config files ──────────────────────────────────────────
tmpdir = tempfile.mkdtemp()

Path(f"{tmpdir}/.env").write_text("""
# Base config
APP_NAME=MyApp
PORT=8080
DEBUG=false
TAGS=web,api,v2
""")

Path(f"{tmpdir}/config.json").write_text(json.dumps({
    "port": 9090,
    "database": {"host": "localhost", "port": 5432},
    "env": "dev",
}))

Path(f"{tmpdir}/config.local.json").write_text(json.dumps({
    "env": "prod",
    "port": 443,
}))


# ── Example 1: Basic load ─────────────────────────────────────────────────────
print("\n[1] Basic .env load")
c = ConfigSmith().load(f"{tmpdir}/.env")
print(f"  APP_NAME = {c.get('APP_NAME')}")
print(f"  PORT     = {c.get('PORT')}")


# ── Example 2: Fallback chain ─────────────────────────────────────────────────
print("\n[2] Fallback chain (.env → config.json → config.local.json)")
c = (ConfigSmith()
     .load(f"{tmpdir}/.env")
     .load(f"{tmpdir}/config.json")
     .load(f"{tmpdir}/config.local.json"))
print(f"  port = {c.get('port')}  (config.local.json wins)")
print(f"  env  = {c.get('env')}   (config.local.json wins)")
print(f"  APP_NAME = {c.get('APP_NAME')}  (from .env, not overridden)")


# ── Example 3: Type casting with schema ───────────────────────────────────────
print("\n[3] Type casting")
schema = {
    "PORT":  Field(int,  default=8080,  description="HTTP port"),
    "DEBUG": Field(bool, default=False, description="Enable debug mode"),
    "TAGS":  Field(list, default=[],    description="Comma-separated tags"),
}
c = ConfigSmith(schema=schema).load(f"{tmpdir}/.env")
port  = c.get("PORT")
debug = c.get("DEBUG")
tags  = c.get("TAGS")
print(f"  PORT  = {port!r}  (type: {type(port).__name__})")
print(f"  DEBUG = {debug!r}  (type: {type(debug).__name__})")
print(f"  TAGS  = {tags!r}  (type: {type(tags).__name__})")


# ── Example 4: Schema validation ──────────────────────────────────────────────
print("\n[4] Schema validation")
schema = {
    "env":  Field(str, choices=["dev", "staging", "prod"], description="App environment"),
    "port": Field(int, default=8080, validator=lambda v: 1 <= v <= 65535),
}
c = ConfigSmith(schema=schema).load(f"{tmpdir}/config.json")
try:
    c.validate()
    print(f"  ✅ Valid! env={c.get('env')}, port={c.get('port')}")
except ConfigValidationError as e:
    print(f"  ❌ {e}")


# ── Example 5: Validation errors ──────────────────────────────────────────────
print("\n[5] Validation errors (missing required, bad choices)")
schema = {
    "api_key": Field(str,  description="Required API key"),
    "env":     Field(str,  choices=["dev", "prod"]),
    "workers": Field(int,  default=4, validator=lambda v: v > 0),
}
c = ConfigSmith(schema=schema).load_dict({"env": "staging", "workers": "-1"})
try:
    c.validate()
except ConfigValidationError as e:
    for err in e.errors:
        print(f"  • {err}")


# ── Example 6: Env var overrides ──────────────────────────────────────────────
print("\n[6] Environment variable override")
os.environ["PORT"] = "7777"
schema = {"PORT": Field(int, default=8080)}
c = ConfigSmith(schema=schema).load(f"{tmpdir}/.env").load_env()
print(f"  PORT = {c.get('PORT')}  (env var overrides .env file)")
del os.environ["PORT"]


# ── Example 7: chain() shortcut ───────────────────────────────────────────────
print("\n[7] chain() shortcut")
c = ConfigSmith().chain(
    f"{tmpdir}/.env",
    f"{tmpdir}/config.json",
    f"{tmpdir}/config.local.json",
    "/nonexistent/config.yaml",  # optional=True by default, silently skipped
)
print(f"  Loaded {len(c._layers)} layers")
print(f"  port = {c.get('port')}")


print("\n" + "=" * 60)
print("  Done!")
print("=" * 60)
