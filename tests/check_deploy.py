"""Host-only deployment tests: python3 -m unittest tests.check_deploy -q."""

from contextlib import closing, redirect_stdout
import io
import json
import os
from pathlib import Path
import pwd
import shutil
import socket
import sqlite3
import subprocess
import sys
import tarfile
import tempfile
from types import SimpleNamespace
import unittest
import uuid
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "deploy"))
import manage
import release
import data
import ci

ROOT = Path(__file__).resolve().parents[1]


class TestDeployment(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))

    def source_copy(self):
        source = self.tmp / "source"
        source.mkdir()
        for name in release.FILES:
            target = source / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, target)
        return source

    def test_allowlist_excludes_runtime_secrets_and_binds_manifest_to_content(self):
        source = self.source_copy()
        secret = "private-fixture-" + uuid.uuid4().hex
        (source / ".env").write_text(secret)
        (source / "deploy/server.env").write_text("OTHER_SECRET_VALUE")
        manifest = release.prepare(source, self.tmp / "review")
        self.assertEqual(set(manifest["files"]), set(release.FILES))
        self.assertEqual(manifest["release"], release.identifier(manifest["files"]))
        with tarfile.open(self.tmp / "review/release.tar.gz") as archive:
            self.assertEqual(set(archive.getnames()), set(release.FILES))
            self.assertTrue(all(secret.encode() not in archive.extractfile(e).read() for e in archive))

    def test_corrupt_archive_fails_before_extraction(self):
        release.prepare(ROOT, self.tmp / "original")
        stage = self.tmp / "corrupt"
        stage.mkdir()
        for name in ("manifest.json", "release.tar.gz"):
            shutil.copyfile(self.tmp / "original" / name, stage / name)
            (stage / name).chmod(0o600)
        with (stage / "release.tar.gz").open("ab") as stream:
            stream.write(b"corruption")
        with self.assertRaises(ValueError):
            release.unpack(stage)
        self.assertFalse((stage / "code").exists())

    def test_links_in_release_sources_are_rejected(self):
        source = self.source_copy()
        (source / "app.py").unlink()
        (source / "app.py").symlink_to(ROOT / "app.py")
        with self.assertRaises(ValueError):
            release.prepare(source, self.tmp / "linked")

    def test_manifest_rejects_unknown_paths(self):
        files = dict.fromkeys(release.FILES, "a" * 64)
        files["../escape"] = files.pop("app.py")
        with self.assertRaises(ValueError):
            release.validate_manifest({"release": release.identifier(files), "files": files, "archive_sha256": "b" * 64})

    def test_private_outer_release_has_image_readable_code_directories(self):
        previous = os.umask(0o077)
        try:
            release.prepare(ROOT, self.tmp / "review")
        finally:
            os.umask(previous)
        self.assertEqual((self.tmp / "review").stat().st_mode & 0o777, 0o700)
        self.assertEqual((self.tmp / "review/code/templates").stat().st_mode & 0o777, 0o755)
        self.assertEqual((self.tmp / "review/code/app.py").stat().st_mode & 0o777, 0o644)

    def test_recovery_record_rejects_path_escape_and_mutable_image_tags(self):
        for value in ({"release": "../tradingSupport", "image": "sha256:" + "a" * 64},
                      {"release": "a" * 16, "image": "allstocks:latest"}):
            with self.assertRaises(ValueError):
                manage.validate_record(value)

    def test_preflight_rejects_symlinked_target_before_docker_calls(self):
        target = self.tmp / "unrelated"
        target.mkdir()
        root = self.tmp / "allstocksDatabase"
        root.symlink_to(target)
        with patch.object(manage.os, "geteuid", return_value=0), \
                patch.object(manage.socket, "gethostname", return_value="tradingsupport-vnic"), \
                patch.object(manage, "docker", side_effect=AssertionError("Unexpected Docker call")), self.assertRaises(ValueError):
            manage.preflight(root, setup=True)

    def test_preflight_refuses_foreign_upstream_alias(self):
        caddy = {"State": {"Running": True}, "NetworkSettings": {"Networks": {manage.NETWORK: {}}}}
        network = {"Driver": "bridge", "Internal": False, "Containers": {"foreign": {}}}
        foreign = {"NetworkSettings": {"Networks": {manage.NETWORK: {"Aliases": ["allstocks-database-app"]}}},
                   "Config": {"Labels": {"com.docker.compose.project": "other-project"}}}
        def docker(*args):
            if args[:2] == ("compose", "version"):
                return "2.40.3"
            if args[:2] == ("network", "inspect"):
                return json.dumps([network])
            if args[0] == "inspect":
                return json.dumps([caddy if args[1] == "trading-assistant-caddy-1" else foreign])
            return ""
        with patch.object(manage.os, "geteuid", return_value=0), \
                patch.object(manage.socket, "gethostname", return_value="tradingsupport-vnic"), \
                patch.object(manage, "docker", side_effect=docker), patch.object(manage, "run", return_value="enabled"), \
                self.assertRaisesRegex(ValueError, "alias"):
            manage.preflight(self.tmp / "new", setup=True)

    def test_readiness_gate_cannot_be_optimized_away(self):
        for table in ("stocks", "crypto"):
            with closing(sqlite3.connect(self.tmp / (table + ".db"))) as conn, conn:
                conn.execute("CREATE TABLE " + table + " (id INTEGER)")
        fake_refresh = SimpleNamespace(STATES={"completed"}, status=lambda *args: {"state": "completed", "paused": False})
        response = unittest.mock.MagicMock()
        response.__enter__.return_value.status = 200
        with patch.dict(os.environ, {"DB_PATH": str(self.tmp / "stocks.db"), "CRYPTO_DB_PATH": str(self.tmp / "crypto.db")}), \
                patch.dict(sys.modules, {"refresh": fake_refresh}), patch("urllib.request.urlopen", return_value=response), \
                self.assertRaisesRegex(RuntimeError, "readiness"):
            exec(compile(manage.HEALTH, "health-probe", "exec", optimize=2), {})

    def test_docker_failure_does_not_echo_environment_or_inspect_output(self):
        secret = "fixture-private-" + uuid.uuid4().hex
        result = subprocess.CompletedProcess(["docker"], 1, stdout=secret, stderr=secret)
        with patch.object(manage.subprocess, "run", return_value=result), self.assertRaises(RuntimeError) as error:
            manage.run(["docker", "inspect", "fixture"])
        self.assertNotIn(secret, str(error.exception))

    def test_environment_is_literal_and_never_executes_shell(self):
        path = self.tmp / "settings"
        path.write_text("AS_HOST=$(touch injected)\n")
        path.chmod(0o600)
        with self.assertRaises(ValueError):
            manage.settings(path, {"AS_HOST"})
        self.assertFalse((self.tmp / "injected").exists())

    def test_environment_rejects_shared_files_and_unknown_keys(self):
        path = self.tmp / "settings"
        path.write_text("DOCKER_HOST=ssh://other\n")
        with self.assertRaises(ValueError):
            manage.settings(path, {"AS_HOST"})
        path.chmod(0o600)
        with self.assertRaises(ValueError):
            manage.settings(path, {"AS_HOST"})

    def test_lock_timeout_and_failure_release_and_child_inheritance(self):
        path = self.tmp / "gate"
        with manage.locked(path, create=True):
            fd = manage.LOCK_FD
            with self.assertRaises(TimeoutError), manage.locked(path, create=True):
                pass
            result = manage.run([sys.executable, "-c", "import os,sys; print(os.fstat(int(sys.argv[1])).st_ino)", str(fd)])
            self.assertEqual(int(result), os.fstat(fd).st_ino)
        self.assertIsNone(manage.LOCK_FD)
        with self.assertRaises(RuntimeError):
            with manage.locked(path):
                raise RuntimeError("failure before cutover")
        with manage.locked(path):
            pass

    def test_symlinked_gate_and_unbounded_timeout_rejected(self):
        path = self.tmp / "gate"
        target = self.tmp / "target"
        target.write_text("untouched")
        path.symlink_to(target)
        with self.assertRaises(OSError), manage.locked(path, create=True):
            pass
        self.assertEqual(target.read_text(), "untouched")
        with self.assertRaises(ValueError), manage.locked(self.tmp / "other", float("inf"), create=True):
            pass

    def test_real_sqlite_backup_and_disposable_restore_checks(self):
        source, backup = self.tmp / "data", self.tmp / "backup"
        source.mkdir(); backup.mkdir()
        for name in data.NAMES:
            with closing(sqlite3.connect(source / name)) as conn, conn:
                conn.execute("CREATE TABLE sample (id INTEGER PRIMARY KEY, value TEXT)")
                conn.execute("INSERT INTO sample VALUES (1,'kept')")
        report = data.backup(source, backup)
        self.assertTrue(all(item["counts"] == {"sample": 1} for item in report.values()))
        with patch.object(data, "initialize"):
            self.assertEqual(data.check(backup), report)
        def incompatible(directory):
            with closing(sqlite3.connect(directory / data.NAMES[0])) as conn, conn:
                conn.execute("ALTER TABLE sample ADD COLUMN extra INTEGER")
        with patch.object(data, "initialize", side_effect=incompatible), self.assertRaises(ValueError):
            data.check(backup)
        self.assertEqual(data.describe(source / data.NAMES[0])["counts"], {"sample": 1})

    def test_only_the_reviewed_stock_migration_passes_the_data_check(self):
        # Exact stocks DDL of the installed release, as stored by SQLite after its old migration.
        legacy = ("CREATE TABLE stocks (\n                ticker TEXT PRIMARY KEY,\n                name TEXT,\n"
                  "                exchange TEXT,\n                opening_price REAL,\n"
                  "                year_max REAL,\n                year_min REAL,\n"
                  "                all_time_max REAL,\n                all_time_min REAL,\n"
                  "                status_tag TEXT,\n                last_updated TEXT\n            )")
        backup = self.tmp / "backup"
        backup.mkdir()
        with closing(sqlite3.connect(backup / data.NAMES[0])) as conn, conn:
            conn.execute(legacy)
            conn.execute("ALTER TABLE stocks ADD COLUMN instrument_type TEXT NOT NULL DEFAULT 'STOCK'")
            conn.execute("INSERT INTO stocks (ticker) VALUES ('AAPL_US_EQ')")
        for name in data.NAMES[1:]:
            with closing(sqlite3.connect(backup / name)) as conn, conn:
                conn.execute("CREATE TABLE sample (id INTEGER PRIMARY KEY)")
        columns = [part.strip() for part in data.STOCK_COLUMNS.split(",") if part.strip()]
        members = ("CREATE TABLE IF NOT EXISTS universe_members (\n    ticker TEXT PRIMARY KEY,\n"
                   "    isin TEXT NOT NULL,\n    country TEXT NOT NULL,\n    rank INTEGER NOT NULL,\n"
                   "    volatility REAL NOT NULL,\n    selected_at TEXT NOT NULL\n)")

        def migrate(directory, extra=(), table=members):
            with closing(sqlite3.connect(directory / data.NAMES[0])) as conn, conn:
                existing = {row[1] for row in conn.execute("PRAGMA table_info(stocks)")}
                for column in columns:
                    if column.split()[0] not in existing:
                        conn.execute("ALTER TABLE stocks ADD COLUMN " + column)
                conn.execute(table)
                for statement in extra:
                    conn.execute(statement)

        with patch.object(data, "initialize", side_effect=migrate):
            report = data.check(backup)
        self.assertEqual(report[data.NAMES[0]]["counts"], {"stocks": 1, "universe_members": 0})
        self.assertEqual(data.describe(backup / data.NAMES[0])["counts"], {"stocks": 1})
        migrated = self.tmp / "migrated"
        shutil.copytree(backup, migrated)
        migrate(migrated)
        with patch.object(data, "initialize", side_effect=migrate):
            data.check(migrated)  # Already migrated: no difference.
        refused = (
            ["ALTER TABLE stocks ADD COLUMN unreviewed TEXT"],
            ["INSERT INTO stocks (ticker) VALUES ('NEW_US_EQ')"],
            ["INSERT INTO universe_members VALUES ('AAPL_US_EQ','US0378331005','US',1,0.5,'now')"],
            ["CREATE TABLE unreviewed (id INTEGER)"],
            ["CREATE INDEX stocks_country ON stocks(country)"],
        )
        for extra in refused:
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                with patch.object(data, "initialize", side_effect=lambda d: migrate(d, extra)):
                    data.check(backup)
        def other_database(directory):
            migrate(directory)
            with closing(sqlite3.connect(directory / data.NAMES[1])) as conn, conn:
                conn.execute("ALTER TABLE sample ADD COLUMN extra INTEGER")
        with patch.object(data, "initialize", side_effect=other_database), self.assertRaises(ValueError):
            data.check(backup)
        wrong_table = lambda d: migrate(d, table="CREATE TABLE universe_members (ticker TEXT PRIMARY KEY)")
        with patch.object(data, "initialize", side_effect=wrong_table), self.assertRaises(ValueError):
            data.check(backup)

    def test_failed_candidate_checks_do_not_touch_current_installation(self):
        root = self.tmp / "allstocksDatabase"
        release.prepare(ROOT, self.tmp / "stage")
        with patch.object(manage, "preflight"), patch.object(manage, "validate_environment", return_value={}), \
                patch.object(manage, "docker", side_effect=RuntimeError("candidate build failed")):
            with self.assertRaises(RuntimeError):
                manage.apply(root, self.tmp / "stage", setup=True)
        self.assertFalse(root.exists())

    def fake_cli(self, args, docker_exit=0, host=None):
        source = self.source_copy()
        if host:
            (source / "deploy/server.env").write_text("AS_HOST=" + host + "\n")
            (source / "deploy/server.env").chmod(0o600)
        fake = self.tmp / "bin"
        fake.mkdir()
        log = self.tmp / "commands"
        for name in ("docker", "ssh", "scp"):
            script = fake / name
            script.write_text("#!/usr/bin/env python3\nimport os,sys\nwith open(os.environ['FAKE_COMMAND_LOG'],'a') as f: f.write(sys.argv[0]+'\\n')\nsys.exit(int(os.environ['FAKE_DOCKER_EXIT']) if sys.argv[0].endswith('docker') else 97)\n")
            script.chmod(0o700)
        environment = os.environ | {"PATH": str(fake) + ":" + os.environ["PATH"], "FAKE_COMMAND_LOG": str(log),
                                    "FAKE_DOCKER_EXIT": str(docker_exit)}
        result = subprocess.run(["bash", str(source / "deploy/update.sh"), *args],
                                env=environment, text=True, capture_output=True)
        return result, log.read_text().splitlines()

    def test_cli_dry_run_never_uses_ssh_or_reads_environment(self):
        result, log = self.fake_cli(["--dry-run", "--env", "/missing/private.env",
                                     "--server-config", "/missing/private-ssh.env"])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Dry run complete", result.stdout)
        self.assertTrue(all(line.endswith("docker") for line in log))

    def test_failed_local_tests_stop_before_ssh(self):
        result, log = self.fake_cli([], docker_exit=7, host="fixture")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("exit 7", result.stderr)
        self.assertTrue(all(line.endswith("docker") for line in log))

    def test_option_shaped_ssh_target_is_rejected_before_connecting(self):
        result, log = self.fake_cli([], host="-evil@host")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("AS_HOST", result.stderr)
        self.assertTrue(all(line.endswith("docker") for line in log))

    def test_unmatched_environment_quotes_are_rejected(self):
        path = self.tmp / "settings"
        path.write_text('AS_HOST="unclosed\n')
        path.chmod(0o600)
        with self.assertRaises(ValueError):
            manage.settings(path, {"AS_HOST"})

    def test_target_identity_is_checked_before_staging_or_uploading_credentials(self):
        source = self.source_copy()
        config = source / "deploy/server.env"
        config.write_text("AS_HOST=fixture\n")
        config.chmod(0o600)
        environment = self.tmp / "dummy.env"
        environment.write_text("APP_PUBLIC_ORIGIN=https://stocks.skyboyz1.duckdns.org\n"
                               "APP_SECRET_KEY=private-review-fixture-01234567890123456789\n"
                               "T212_API_KEY=dummy-stock\nCOINGECKO_API_KEY=dummy-crypto\n")
        environment.chmod(0o600)
        identities = [("tradingsupport-vnic", "ubuntu", "/home/ubuntu"),
                      ("wrong-server", "ubuntu", "/home/ubuntu"),
                      ("tradingsupport-vnic", "other", "/home/ubuntu"),
                      ("tradingsupport-vnic", "ubuntu", "/other/home")]
        for mode in ("setup", "update"):
            for hostname, username, home in identities:
                with self.subTest(mode=mode, hostname=hostname, username=username, home=home):
                    calls = []
                    stage_writes = []
                    def remote(command, **kwargs):
                        calls.append(command)
                        if len(calls) == 1:
                            parsed = manage.shlex.split(command[-1])
                            output = io.StringIO()
                            with patch.object(socket, "gethostname", return_value=hostname), \
                                    patch.object(pwd, "getpwuid", return_value=SimpleNamespace(pw_name=username)), \
                                    patch.object(Path, "home", return_value=Path(home)), \
                                    patch.object(sys, "argv", ["-c", *parsed[3:]]), \
                                    patch.object(Path, "mkdir") as mkdir, redirect_stdout(output):
                                try:
                                    exec(compile(parsed[2], "ssh-bootstrap", "exec", optimize=2), {})
                                except SystemExit:
                                    raise RuntimeError("ssh failed (exit 1)") from None
                                finally:
                                    stage_writes.append(mkdir.call_count)
                            return output.getvalue().strip()
                        return ""
                    def temporary(**kwargs):
                        path = self.tmp / ("client-review-" + uuid.uuid4().hex)
                        path.mkdir(mode=0o700)
                        return str(path)
                    args = SimpleNamespace(command=mode, env=str(environment), dry_run=False,
                                           test_image="fixture:cached", drain_timeout=0)
                    with patch.object(manage, "__file__", str(source / "deploy/manage.py")), \
                            patch.object(manage, "image_tests"), patch.object(manage, "run", side_effect=remote), \
                            patch.object(manage.tempfile, "mkdtemp", side_effect=temporary), \
                            redirect_stdout(io.StringIO()):
                        if (hostname, username, home) == identities[0]:
                            manage.local(args)
                            self.assertEqual([call[0] for call in calls], ["ssh", "scp", "scp", "ssh", "ssh"])
                            self.assertTrue(calls[2][-1].endswith("/environment"))
                            self.assertIn("_apply", manage.shlex.split(calls[-1][-1]))
                            self.assertEqual(stage_writes, [1])
                        else:
                            with self.assertRaisesRegex(RuntimeError, "ssh failed"):
                                manage.local(args)
                            self.assertEqual([call[0] for call in calls], ["ssh"])
                            self.assertEqual(stage_writes, [0])
                    self.assertTrue(all("StrictHostKeyChecking=yes" in call for call in calls))

    def test_verified_ssh_transport_keeps_stage_identity_and_helper_checksum_gate(self):
        source = self.source_copy()
        (source / "deploy/server.env").write_text("AS_HOST=fixture\n")
        (source / "deploy/server.env").chmod(0o600)
        calls = []
        def remote(args, **kwargs):
            calls.append(args)
            if len(calls) == 1:
                parsed = manage.shlex.split(args[-1])
                return "/home/ubuntu/" + parsed[-1]
            return ""
        def temporary(**kwargs):
            path = self.tmp / "client-review"
            path.mkdir(mode=0o700)
            return str(path)
        args = SimpleNamespace(command="update", env=None, dry_run=False, test_image="fixture:cached", drain_timeout=0)
        with patch.object(manage, "__file__", str(source / "deploy/manage.py")), \
                patch.object(manage, "image_tests"), patch.object(manage, "run", side_effect=remote), \
                patch.object(manage.tempfile, "mkdtemp", side_effect=temporary), redirect_stdout(io.StringIO()):
            manage.local(args)
        self.assertEqual([call[0] for call in calls], ["ssh", "scp", "ssh", "ssh"])
        self.assertTrue(all("StrictHostKeyChecking=yes" in call for call in calls))
        command = manage.shlex.split(calls[2][-1])
        verifier = command[2]
        stage = self.tmp / "uploaded"
        stage.mkdir()
        (stage / "release.py").write_bytes((source / "deploy/release.py").read_bytes())
        expected = release.digest((stage / "release.py").read_bytes())
        with patch.object(sys, "argv", ["-c", str(stage), expected]), patch.object(os, "execv") as execute:
            exec(compile(verifier, "transport-verifier", "exec", optimize=2), {})
            execute.assert_called_once()
        (stage / "release.py").write_text("corrupted helper")
        with patch.object(sys, "argv", ["-c", str(stage), expected]), patch.object(os, "execv") as execute, \
                self.assertRaises(SystemExit):
            exec(compile(verifier, "transport-verifier", "exec", optimize=2), {})
        execute.assert_not_called()

    def test_explicit_ci_settings_keep_local_config_and_pin_ssh_trust(self):
        source = self.source_copy()
        default = source / "deploy/server.env"
        default.write_text("AS_HOST=-must-not-be-read\n")
        default.chmod(0o600)
        key, known, config = (self.tmp / name for name in ("key", "known_hosts", "ci.env"))
        key.write_text("dummy-private-key")
        known.write_text("server.example ssh-ed25519 dummy-public-key\n")
        config.write_text("AS_HOST=ubuntu@server.example\nAS_KEY=" + str(key)
                          + "\nAS_KNOWN_HOSTS=" + str(known) + "\n")
        for path in (key, known, config):
            path.chmod(0o600)
        calls = []
        def remote(command, **kwargs):
            calls.append(command)
            if command[0] == "ssh" and len(calls) == 1:
                return "/home/ubuntu/" + manage.shlex.split(command[-1])[-1]
            return ""
        def temporary(**kwargs):
            path = self.tmp / ("client-" + uuid.uuid4().hex)
            path.mkdir(mode=0o700)
            return str(path)
        args = SimpleNamespace(command="update", env=None, dry_run=False, test_image="fixture:cached",
                               drain_timeout=300, server_config=str(config))
        with patch.object(manage, "__file__", str(source / "deploy/manage.py")), \
                patch.object(manage, "image_tests") as tests, \
                patch.object(manage, "run", side_effect=remote), \
                patch.object(manage.tempfile, "mkdtemp", side_effect=temporary), redirect_stdout(io.StringIO()):
            manage.local(args)
            tests.assert_called_once()
            self.assertEqual([call[0] for call in calls], ["ssh", "scp", "ssh", "ssh"])
            for call in calls:
                for option in ("StrictHostKeyChecking=yes", "UserKnownHostsFile=" + str(known),
                               "GlobalKnownHostsFile=/dev/null", "IdentitiesOnly=yes", "IdentityAgent=none"):
                    self.assertIn(option, call)
                self.assertEqual(call[call.index("-F") + 1], "/dev/null")
                self.assertEqual(call[call.index("-i") + 1], str(key))
            self.assertEqual(default.read_text(), "AS_HOST=-must-not-be-read\n")
            calls.clear()
            known.chmod(0o644)
            with self.assertRaises(ValueError):
                manage.local(args)
            self.assertEqual(calls, [])


class TestCiDeployment(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="allstocks-ci-deploy-test-")))
        self.root = self.tmp / "repo"
        self.root.mkdir()
        self.execute_real = subprocess.run
        key = self.tmp / "fixture-key"
        self.execute_real(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", str(key)],
                          capture_output=True, check=True)
        self.sha, self.release = "a" * 40, "b" * 16
        self.env = {
            "GITHUB_EVENT_NAME": "push", "GITHUB_REF": "refs/heads/main",
            "GITHUB_REPOSITORY": ci.REPOSITORY, "GITHUB_SHA": self.sha,
            "ENABLE_AUTO_DEPLOY": "true", "CI_VERIFY_RESULT": "success",
            "GH_TOKEN": "dummy-read-token", "DEPLOY_HOST": "server.example",
            "DEPLOY_SSH_KEY": key.read_text(),
            "DEPLOY_KNOWN_HOSTS": "server.example " + key.with_suffix(".pub").read_text(),
            "GITHUB_STEP_SUMMARY": str(self.tmp / "summary"),
        }
        self.head, self.dirty, self.api_heads = self.sha, "", [self.sha, self.sha]
        self.commands, self.private_dirs = [], set()
        self.updater_exit, self.build_exit = 0, 0
        self.updater_output = "Reviewed release " + self.release + ": /private/fixture\n"

    def execute(self, command, **kwargs):
        self.commands.append(command)
        for name in ("DEPLOY_SSH_KEY", "DEPLOY_KNOWN_HOSTS", "GH_TOKEN", "GITHUB_TOKEN"):
            self.assertNotIn(name, kwargs.get("env", {}))
        if command[:3] == ["git", "rev-parse", "HEAD"]:
            output, code = self.head, 0
        elif command[:2] == ["git", "status"]:
            output, code = self.dirty, 0
        elif command[0] == "ssh-keygen":
            path = Path(command[-1])
            self.private_dirs.add(path.parent)
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
            self.assertEqual(path.parent.stat().st_mode & 0o777, 0o700)
            return self.execute_real(command, **kwargs)
        elif command[0] == "docker":
            self.assertEqual(command[1:4], ["--host", "unix:///var/run/docker.sock", "build"])
            output, code = "", self.build_exit
        elif command[0] == "bash":
            self.assertEqual(command[:3], ["bash", str(self.root / "deploy/update.sh"), "--server-config"])
            self.assertEqual(len(command), 4)
            cfg = manage.settings(Path(command[3]), {"AS_HOST", "AS_KEY", "AS_KNOWN_HOSTS"})
            self.assertEqual(cfg["AS_HOST"], "ubuntu@server.example")
            self.assertTrue(Path(cfg["AS_KEY"]).is_file())
            self.assertTrue(Path(cfg["AS_KNOWN_HOSTS"]).is_file())
            output, code = self.updater_output, self.updater_exit
        else:
            raise AssertionError("Unexpected tool: " + command[0])
        return subprocess.CompletedProcess(command, code, stdout=output, stderr="dummy-private-tool-error")

    def api(self, request, **kwargs):
        self.assertEqual(request.full_url, "https://api.github.com/repos/Afanyi/HighLowDb/git/ref/heads/main")
        response = MagicMock()
        response.__enter__.return_value.read.return_value = json.dumps(
            {"object": {"sha": self.api_heads.pop(0)}}).encode()
        return response

    def run_ci(self):
        self.commands.clear()
        out, err = io.StringIO(), io.StringIO()
        with patch.dict(os.environ, self.env, clear=True), patch.object(ci, "ROOT", self.root), \
                patch.object(ci.subprocess, "run", side_effect=self.execute), \
                patch.object(ci.urllib.request, "urlopen", side_effect=self.api) as api, \
                redirect_stdout(out), patch("sys.stderr", err):
            code = ci.main()
        self.assertTrue(all(not path.exists() for path in self.private_dirs))
        combined = out.getvalue() + err.getvalue()
        if self.env.get("DEPLOY_SSH_KEY"):
            self.assertNotIn(self.env["DEPLOY_SSH_KEY"], combined)
        self.assertNotIn("dummy-private-tool-error", combined)
        self.assertNotIn("dummy-read-token", combined)
        return code, combined, api.call_count

    def test_success_reuses_updater_reports_identity_and_cleans_private_files(self):
        code, output, api_calls = self.run_ci()
        self.assertEqual(code, 0, output)
        self.assertEqual(api_calls, 2)
        self.assertIn(self.sha, output)
        self.assertIn(self.release, output)
        self.assertIn("**succeeded**", (self.tmp / "summary").read_text())
        self.assertEqual(len([c for c in self.commands if c[0] == "bash"]), 1)

    def test_manual_run_on_main_deploys_even_with_switch_off(self):
        self.env.update(GITHUB_EVENT_NAME="workflow_dispatch", ENABLE_AUTO_DEPLOY="false")
        code, output, _ = self.run_ci()
        self.assertEqual(code, 0, output)
        self.assertEqual(len([c for c in self.commands if c[0] == "bash"]), 1)

    def test_manual_run_keeps_branch_repository_and_verification_gates(self):
        self.env.update(GITHUB_EVENT_NAME="workflow_dispatch", ENABLE_AUTO_DEPLOY="")
        for name, value in (("GITHUB_REF", "refs/heads/dev"), ("GITHUB_REF", "refs/tags/main"),
                            ("GITHUB_REPOSITORY", "other/fork"), ("CI_VERIFY_RESULT", "failure"),
                            ("CI_VERIFY_RESULT", "")):
            with self.subTest(name=name, value=value):
                original = self.env[name]
                self.env[name] = value
                try:
                    code, _, api_calls = self.run_ci()
                    self.assertEqual((code, api_calls, self.commands), (1, 0, []))
                finally:
                    self.env[name] = original

    def test_ineligible_runs_never_prepare_credentials_build_or_update(self):
        for name, value in (("GITHUB_EVENT_NAME", "pull_request"), ("GITHUB_EVENT_NAME", "schedule"),
                            ("GITHUB_REF", "refs/heads/dev"), ("GITHUB_REF", "refs/heads/feature/example"),
                            ("GITHUB_REF", "refs/tags/main"), ("GITHUB_REPOSITORY", "other/fork"),
                            ("ENABLE_AUTO_DEPLOY", "false"), ("ENABLE_AUTO_DEPLOY", ""),
                            ("CI_VERIFY_RESULT", "failure"), ("CI_VERIFY_RESULT", "skipped"),
                            ("CI_VERIFY_RESULT", "cancelled"), ("CI_VERIFY_RESULT", "")):
            with self.subTest(name=name, value=value):
                original = self.env[name]
                self.env[name] = value
                try:
                    code, _, api_calls = self.run_ci()
                    self.assertEqual(code, 1)
                    self.assertEqual(api_calls, 0)
                    self.assertEqual(self.commands, [])
                finally:
                    self.env[name] = original

    def test_old_commit_is_rejected_before_credential_materialization(self):
        self.api_heads = ["f" * 40]
        code, _, _ = self.run_ci()
        self.assertEqual(code, 1)
        self.assertTrue(all(c[0] == "git" for c in self.commands))
        self.assertEqual(self.private_dirs, set())

    def test_main_advancing_during_build_prevents_updater_and_cleans_key(self):
        self.api_heads = [self.sha, "f" * 40]
        code, _, api_calls = self.run_ci()
        self.assertEqual(code, 1)
        self.assertEqual(api_calls, 2)
        self.assertTrue(any(c[0] == "docker" for c in self.commands))
        self.assertFalse(any(c[0] == "bash" for c in self.commands))

    def test_wrong_checkout_and_dirty_worktree_stop_before_api_or_build(self):
        for head, dirty in (("f" * 40, ""), (self.sha, " M app.py")):
            with self.subTest(head=head, dirty=dirty):
                self.head, self.dirty = head, dirty
                code, _, api_calls = self.run_ci()
                self.assertEqual(code, 1)
                self.assertEqual(api_calls, 0)
                self.assertTrue(all(c[0] == "git" for c in self.commands))

    def test_missing_settings_fail_without_build_or_update(self):
        for name in ("DEPLOY_HOST", "DEPLOY_SSH_KEY", "DEPLOY_KNOWN_HOSTS", "GH_TOKEN"):
            with self.subTest(name=name):
                original = self.env[name]
                self.env[name] = ""
                self.api_heads = [self.sha]
                try:
                    code, _, _ = self.run_ci()
                    self.assertEqual(code, 1)
                    self.assertTrue(all(c[0] == "git" for c in self.commands))
                finally:
                    self.env[name] = original

    def test_known_host_mismatch_and_fingerprint_are_rejected_before_build(self):
        for known in ("SHA256:fingerprint-is-not-a-host-entry", self.env["DEPLOY_KNOWN_HOSTS"].replace("server.example", "wrong.example")):
            with self.subTest(known=known.split()[0]):
                self.env["DEPLOY_KNOWN_HOSTS"] = known
                self.api_heads = [self.sha]
                code, _, _ = self.run_ci()
                self.assertEqual(code, 1)
                self.assertFalse(any(c[0] in {"docker", "bash"} for c in self.commands))

    def test_hashed_known_hosts_are_supported(self):
        known = self.tmp / "hashed-hosts"
        known.write_text(self.env["DEPLOY_KNOWN_HOSTS"])
        self.execute_real(["ssh-keygen", "-H", "-f", str(known)], capture_output=True, check=True)
        self.env["DEPLOY_KNOWN_HOSTS"] = known.read_text()
        code, output, _ = self.run_ci()
        self.assertEqual(code, 0, output)

    def test_bad_private_key_is_rejected_before_build_and_not_logged(self):
        self.env["DEPLOY_SSH_KEY"] = "invalid-test-private-key"
        code, _, _ = self.run_ci()
        self.assertEqual(code, 1)
        self.assertFalse(any(c[0] in {"docker", "bash"} for c in self.commands))

    def test_unavailable_github_api_cannot_allow_deployment(self):
        with patch.object(self, "api", side_effect=OSError("dummy-read-token")):
            code, _, api_calls = self.run_ci()
        self.assertEqual(code, 1)
        self.assertEqual(api_calls, 1)
        self.assertTrue(all(c[0] == "git" for c in self.commands))

    def test_failed_build_cleans_credentials_without_starting_update(self):
        self.build_exit = 17
        code, _, _ = self.run_ci()
        self.assertEqual(code, 1)
        self.assertFalse(any(c[0] == "bash" for c in self.commands))

    def test_failed_update_is_failure_and_preserves_safe_release_identity(self):
        self.updater_exit = 19
        self.updater_output += "Deployment stopped: TimeoutError: dummy-private-tool-error\n"
        code, output, _ = self.run_ci()
        self.assertEqual(code, 1)
        self.assertIn(self.release, output)
        self.assertIn("**failed**", (self.tmp / "summary").read_text())

    def test_update_without_release_confirmation_cannot_be_success(self):
        self.updater_output = ""
        code, _, _ = self.run_ci()
        self.assertEqual(code, 1)


class TestBackupRetention(unittest.TestCase):
    """Real files/SQLite/locks and apply flow; only host/Docker operations are faked."""

    def setUp(self):
        self.tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.root = self.tmp / 'installation'
        self.root.mkdir(mode=0o700)
        for name in ('backups', 'releases', 'live'):
            (self.root / name).mkdir(mode=0o700)
        self.live = self.root / 'live'
        for name in data.NAMES:
            with closing(sqlite3.connect(self.live / name)) as conn, conn:
                conn.execute('CREATE TABLE sample (id INTEGER PRIMARY KEY, value TEXT)')
                conn.execute("INSERT INTO sample VALUES (1, 'preserved')")
        self.environment = b'T212_API_KEY=private-retention-fixture\n'
        manage.write_private(self.root / '.env', self.environment)
        self.initial = {'release': '1' * 16, 'image': 'sha256:' + '1' * 64}
        self.running = dict(self.initial)
        (self.root / 'releases' / self.initial['release']).mkdir()
        self.save_current(self.initial)
        (self.live / 'trading212_stocks.db.refresh.gate.lock').touch(mode=0o600)
        original_lock = manage.locked
        from contextlib import contextmanager
        @contextmanager
        def fixture_lock(path, timeout=0, owner=None, create=False):
            with original_lock(path, timeout, os.geteuid() if owner == 10001 else owner, create):
                yield
        self.enterContext(patch.object(manage, 'locked', fixture_lock))
        self.enterContext(patch.object(manage, 'preflight'))
        self.enterContext(patch.object(manage, 'volume_path', return_value=self.live))
        self.enterContext(patch.object(manage, 'validate_environment', return_value={}))
        self.enterContext(patch.object(manage, 'image_tests'))
        self.enterContext(patch.object(manage, 'inspect_app', side_effect=self.inspect))
        self.enterContext(patch.object(manage, 'docker', side_effect=self.docker))
        self.enterContext(patch.object(manage, 'compose', side_effect=self.compose))
        self.enterContext(patch.object(manage, 'healthy', side_effect=self.healthy))
        self.enterContext(patch.object(manage, 'data_operation', side_effect=self.operation))
        self.enterContext(patch.object(data, 'initialize'))
        self.enterContext(redirect_stdout(io.StringIO()))
        self.candidate = None
        self.sequence = 0

    def save_current(self, record):
        manage.write_private(self.root / 'current.json', json.dumps(record).encode())

    def inspect(self, **kwargs):
        return {'Image': self.running['image'], 'Id': 'fixture',
                'State': {'Running': True, 'Health': {'Status': 'healthy'}}}

    def docker(self, *args, **kwargs):
        if args[0] == 'build':
            name = args[2].split(':')[-1]
            self.candidate = {'release': name, 'image': 'sha256:' + release.digest(name.encode())}
        if args[:2] == ('image', 'inspect'):
            return self.candidate['image']
        return ''

    def compose(self, root, record, *args):
        self.running = dict(record)
        return ''

    def healthy(self, root, record, timeout=60):
        if self.running != record:
            raise RuntimeError('Fixture health failure')

    def operation(self, code, image, operation, backup=None, cfg=None):
        if operation == 'backup':
            return json.dumps(data.backup(self.live, backup))
        if operation == 'check':
            return json.dumps(data.check(backup))
        return ''

    def stage(self):
        self.sequence += 1
        source = self.tmp / f'source-{self.sequence}'
        for name in release.FILES:
            path = source / name
            path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, path)
        with (source / 'README.md').open('a') as stream:
            stream.write(f'\nFixture release {self.sequence}\n')
        stage = self.tmp / f'stage-{self.sequence}'
        release.prepare(source, stage)
        return stage

    def names(self):
        return sorted(p.name for p in (self.root / 'backups').iterdir())

    def fixture_backup(self, index, complete=True, lifecycle=None, candidate=None):
        path = self.root / 'backups' / f'20260101T{index:06d}-{index:08x}'
        path.mkdir(mode=0o700)
        record = {'previous': self.initial, 'candidate': candidate or self.initial, 'backup': str(path)}
        if lifecycle is not None:
            record['retention'] = lifecycle
        manage.write_private(path / 'recovery.json', json.dumps(record).encode())
        manage.write_private(path / 'environment', self.environment)
        if complete:
            manage.write_private(path / 'data.json', json.dumps(data.backup(self.live, path)).encode())
        return path

    def fingerprint(self, path):
        return {p.name: p.read_bytes() for p in path.iterdir() if p.is_file()}

    def test_sixteen_updates_rotate_without_manual_cleanup(self):
        original = {name: (self.live / name).read_bytes() for name in data.NAMES}
        created = []
        for n in range(16):
            before = set(self.names())
            manage.apply(self.root, self.stage())
            after = self.names()
            created.extend(sorted(set(after) - before))
            self.assertEqual(after, sorted(created)[-5:])
            self.assertEqual(len(after), min(n + 1, 5))
            for name in after:
                path = self.root / 'backups' / name
                self.assertEqual(json.loads((path / 'data.json').read_text()),
                                 json.loads(json.dumps({key: data.describe(path / key) for key in data.NAMES})))
        self.assertEqual({name: (self.live / name).read_bytes() for name in data.NAMES}, original)
        self.assertEqual((self.root / '.env').read_bytes(), self.environment)

    def test_first_upgrade_rotates_seven_and_twelve_legacy_sets_with_partials(self):
        for count in (7, 12):
            with self.subTest(count=count):
                for path in (self.root / 'backups').iterdir():
                    shutil.rmtree(path)
                self.running = dict(self.initial)
                self.save_current(self.initial)
                self.fixture_backup(0, complete=False)
                sets = [self.fixture_backup(n + 1) for n in range(count)]
                retained = {p.name: self.fingerprint(p) for p in sets[-4:]}
                manage.apply(self.root, self.stage())
                self.assertEqual(len(self.names()), 5)
                for name, files in retained.items():
                    after = self.fingerprint(self.root / 'backups' / name)
                    for key in files.keys() - {'recovery.json'}:
                        self.assertEqual(after[key], files[key])
                self.assertFalse((self.root / 'backups' / '20260101T000000-00000000').exists())


    def test_unresolved_cutover_is_protected_and_recovery_unblocks_update(self):
        pending = self.fixture_backup(1, lifecycle=manage.retention_state(True, True))
        for n in range(2, 8):
            self.fixture_backup(n, lifecycle=manage.retention_state(True, False, 'settled'))
        before = self.fingerprint(pending)
        manage.prune_backups(self.root)
        self.assertTrue(pending.exists())
        self.assertEqual(len(self.names()), 6)
        self.assertEqual(self.fingerprint(pending), before)
        other = self.root / 'backups' / self.names()[-1]
        with self.assertRaisesRegex(ValueError, 'Recover unresolved backup'):
            manage.recover(self.root, other.name)
        with self.assertRaisesRegex(ValueError, 'Unresolved cutover'):
            manage.apply(self.root, self.stage())
        self.assertEqual(len(self.names()), 6)
        with patch.object(manage, 'restore', side_effect=RuntimeError('fixture recovery failure')):
            with self.assertRaises(RuntimeError):
                manage.recover(self.root, pending.name)
        self.assertEqual(json.loads((pending / 'recovery.json').read_text())['retention']['outcome'], 'pending')
        manage.recover(self.root, pending.name)
        self.assertEqual(json.loads((pending / 'recovery.json').read_text())['retention']['outcome'], 'rolled_back')
        manage.apply(self.root, self.stage())
        self.assertEqual(len(self.names()), 5)

    def test_legacy_recovery_and_optional_metadata_preserve_old_restore_contract(self):
        legacy = self.fixture_backup(1)
        manage.recover(self.root, legacy.name)
        record = json.loads((legacy / 'recovery.json').read_text())
        self.assertIn('retention', record)
        old_fields = {key: record[key] for key in ('previous', 'candidate', 'backup')}
        # restore's old three-field contract still works with a retained record.
        manage.restore(self.root, old_fields)
        self.assertEqual(self.running, self.initial)
        self.assertEqual((self.root / '.env').read_bytes(), self.environment)
        manage.apply(self.root, self.stage())

    def test_later_ambiguous_legacy_attempt_is_preserved(self):
        self.fixture_backup(1)
        unknown = self.fixture_backup(2, complete=False, candidate={'release': '2' * 16, 'image': 'sha256:' + '2' * 64})
        before = self.fingerprint(unknown)
        with self.assertRaisesRegex(ValueError, 'ambiguous'):
            manage.apply(self.root, self.stage())
        self.assertEqual(self.fingerprint(unknown), before)
        self.assertEqual(self.running, self.initial)

    def test_partial_failures_and_rejected_candidates_do_not_accumulate(self):
        for n in range(5):
            self.fixture_backup(n, lifecycle=manage.retention_state(True, False, 'settled'))
        original = {name: (self.live / name).read_bytes() for name in data.NAMES}
        original_operation = self.operation
        for failure in ('snapshot', 'rollback-check', 'candidate-check'):
            for attempt in range(12):
                with self.subTest(failure=failure, attempt=attempt):
                    def operation(code, image, kind, backup=None, cfg=None):
                        if failure == 'snapshot' and kind == 'backup':
                            # Realistic interrupted partial database output.
                            shutil.copyfile(self.live / data.NAMES[0], backup / data.NAMES[0])
                            (backup / data.NAMES[0]).chmod(0o600)
                            raise RuntimeError('fixture snapshot error')
                        if kind == 'check' and ((failure == 'rollback-check' and image == self.running['image'])
                                               or (failure == 'candidate-check' and image != self.running['image'])):
                            raise RuntimeError('fixture compatibility rejection')
                        return original_operation(code, image, kind, backup, cfg)
                    with patch.object(manage, 'data_operation', side_effect=operation), self.assertRaises(RuntimeError):
                        manage.apply(self.root, self.stage())
                    self.assertEqual(len(self.names()), 5)
                    self.assertEqual(self.running, self.initial)
                    self.assertEqual((self.root / '.env').read_bytes(), self.environment)
                    self.assertEqual(json.loads((self.root / 'current.json').read_text()), self.initial)
        self.assertEqual({name: (self.live / name).read_bytes() for name in data.NAMES}, original)

    def test_build_and_test_failures_leave_backups_and_live_state_untouched(self):
        backup = self.fixture_backup(1)
        before = self.fingerprint(backup)
        for method in ('docker', 'image_tests'):
            with self.subTest(method=method):
                stage = self.stage()
                with patch.object(manage, method, side_effect=RuntimeError('fixture failure')), self.assertRaises(RuntimeError):
                    manage.apply(self.root, stage)
                self.assertEqual(self.fingerprint(backup), before)
                self.assertEqual(self.running, self.initial)

    def test_failed_cutover_records_rollback_and_failed_rollback_stays_pending(self):
        original_healthy = self.healthy
        def candidate_unhealthy(root, record, timeout=60):
            if record != self.initial:
                raise RuntimeError('fixture candidate unhealthy')
            return original_healthy(root, record, timeout)
        with patch.object(manage, 'healthy', side_effect=candidate_unhealthy), self.assertRaises(RuntimeError):
            manage.apply(self.root, self.stage())
        backup = self.root / 'backups' / self.names()[0]
        self.assertEqual(json.loads((backup / 'recovery.json').read_text())['retention']['outcome'], 'rolled_back')
        self.assertEqual(self.running, self.initial)
        with patch.object(manage, 'healthy', side_effect=candidate_unhealthy), \
                patch.object(manage, 'restore', side_effect=RuntimeError('fixture rollback failed')), self.assertRaisesRegex(RuntimeError, 'rollback failed'):
            manage.apply(self.root, self.stage())
        states = [json.loads((self.root / 'backups' / name / 'recovery.json').read_text())['retention'] for name in self.names()]
        self.assertTrue(any(s['outcome'] == 'pending' and s['cutover'] for s in states))

    def test_unsafe_inventory_never_deletes_an_earlier_eligible_set(self):
        sentinel = self.tmp / 'outside'
        sentinel.write_bytes(b'outside sentinel')
        sentinel.chmod(0o600)
        for damage in ('symlink', 'hardlink', 'shared', 'owner', 'special', 'unknown', 'escape',
                       'corrupt', 'report', 'malformed', 'version', 'null-state', 'directory-link', 'root-link'):
            with self.subTest(damage=damage):
                for p in (self.root / 'backups').iterdir():
                    if p.is_symlink():
                        p.unlink()
                    else:
                        shutil.rmtree(p)
                paths = [self.fixture_backup(n, lifecycle=manage.retention_state(True, False, 'settled')) for n in range(6)]
                target = paths[-1]
                victim = target / 'environment'
                owner_patch = None
                if damage == 'symlink':
                    victim.unlink(); victim.symlink_to(sentinel)
                elif damage == 'hardlink':
                    victim.unlink(); os.link(sentinel, victim)
                elif damage == 'shared':
                    victim.chmod(0o644)
                elif damage == 'owner':
                    original_stat = Path.lstat
                    def wrong_owner(path, *args, **kwargs):
                        result = original_stat(path, *args, **kwargs)
                        if path == victim:
                            values = list(result); values[4] = result.st_uid + 1
                            return os.stat_result(values)
                        return result
                    owner_patch = patch.object(Path, 'lstat', wrong_owner)
                elif damage == 'special':
                    victim.unlink(); os.mkfifo(victim, 0o600)
                elif damage == 'unknown':
                    (target / 'unexpected').write_text('preserve')
                elif damage == 'escape':
                    record = json.loads((target / 'recovery.json').read_text()); record['backup'] = str(self.tmp)
                    manage.write_private(target / 'recovery.json', json.dumps(record).encode())
                elif damage == 'corrupt':
                    (target / data.NAMES[0]).write_bytes(b'not SQLite')
                elif damage == 'report':
                    manage.write_private(target / 'data.json', b'{}')
                elif damage == 'malformed':
                    target.rename(target.with_name('20261399T000000-ffffffff'))
                elif damage in ('version', 'null-state'):
                    record = json.loads((target / 'recovery.json').read_text())
                    if damage == 'version':
                        record['retention']['version'] = 999
                    else:
                        record['retention'] = None
                    manage.write_private(target / 'recovery.json', json.dumps(record).encode())
                elif damage == 'directory-link':
                    shutil.rmtree(target); target.symlink_to(self.tmp, target_is_directory=True)
                elif damage == 'root-link':
                    directory = self.root / 'backups'
                    moved = self.root / 'held-backups'; directory.rename(moved)
                    directory.symlink_to(moved, target_is_directory=True)
                before = self.fingerprint(paths[0])
                with self.assertRaises((ValueError, OSError)):
                    if owner_patch:
                        with owner_patch:
                            manage.prune_backups(self.root)
                    else:
                        manage.prune_backups(self.root)
                self.assertEqual(self.fingerprint(paths[0]), before)
                self.assertEqual(sentinel.read_bytes(), b'outside sentinel')
                if damage == 'root-link':
                    directory.unlink(); moved.rename(directory)
        self.assertEqual(len(self.names()), 6)

    def test_interrupted_retired_deletion_and_atomic_write_leftovers_resume(self):
        paths = [self.fixture_backup(n, lifecycle=manage.retention_state(True, False, 'settled')) for n in range(7)]
        original_unlink = Path.unlink
        removed = []
        def interrupt(path, *args, **kwargs):
            result = original_unlink(path, *args, **kwargs)
            if path.parent == paths[0]:
                removed.append(path.name)
                raise OSError('fixture deletion interrupted')
            return result
        with patch.object(Path, 'unlink', interrupt), self.assertRaises(OSError):
            manage.prune_backups(self.root)
        self.assertTrue(removed)
        self.assertTrue(json.loads((paths[0] / 'recovery.json').read_text())['retention']['retired'])
        manage.prune_backups(self.root)
        self.assertEqual(self.names(), [p.name for p in paths[-5:]])
        survivor = paths[-1]
        temporary = survivor / ('recovery.json.next-' + 'a' * 32)
        temporary.write_bytes(b'interrupted JSON'); temporary.chmod(0o600)
        manage.apply(self.root, self.stage())
        self.assertFalse(temporary.exists())
        # Empty directories after metadata-last unlink are also restart-safe.
        empty = self.root / 'backups' / '20260101T000010-ffffffff'
        empty.mkdir(mode=0o700)
        manage.apply(self.root, self.stage())
        self.assertFalse(empty.exists())
        atomic_only = self.root / 'backups' / '20260101T000011-ffffffff'
        atomic_only.mkdir(mode=0o700)
        leftover = atomic_only / ('recovery.json.next-' + 'b' * 32)
        leftover.write_bytes(b'killed before first publish'); leftover.chmod(0o600)
        manage.apply(self.root, self.stage())
        self.assertFalse(atomic_only.exists())

    def test_existing_deployment_lock_prevents_retention_and_recovery(self):
        paths = [self.fixture_backup(n, lifecycle=manage.retention_state(True, False, 'settled')) for n in range(7)]
        before = {p.name: self.fingerprint(p) for p in paths}
        stage = self.stage()
        with manage.locked(self.root.parent / '.allstocksDatabase.deploy.lock', create=True):
            with self.assertRaises(TimeoutError):
                manage.apply(self.root, stage)
            with self.assertRaises(TimeoutError):
                manage.recover(self.root, paths[-1].name)
        self.assertEqual({p.name: self.fingerprint(p) for p in paths}, before)

    def test_cleanup_error_prevents_cutover_and_does_not_log_credentials(self):
        for n in range(7):
            self.fixture_backup(n, lifecycle=manage.retention_state(True, False, 'settled'))
        stage = self.stage()
        original_unlink = Path.unlink
        def refuse(path, *args, **kwargs):
            if path.parent.parent == self.root / 'backups':
                raise PermissionError('fixture unlink denied')
            return original_unlink(path, *args, **kwargs)
        captured = io.StringIO()
        with redirect_stdout(captured), patch.object(Path, 'unlink', refuse), self.assertRaises(PermissionError):
            manage.apply(self.root, stage)
        self.assertEqual(self.running, self.initial)
        self.assertNotIn(self.environment.decode().strip().split('=')[1], captured.getvalue())
        manage.apply(self.root, self.stage())
        self.assertEqual(len(self.names()), 5)

    def test_file_added_after_validation_is_preserved(self):
        paths = [self.fixture_backup(n, lifecycle=manage.retention_state(True, False, 'settled')) for n in range(7)]
        unexpected = paths[0] / 'operator-added-file'
        original_save = manage.save_recovery
        def inject(record):
            original_save(record)
            if record['retention']['retired'] and Path(record['backup']) == paths[0]:
                unexpected.write_bytes(b'preserve this unexpected file')
                unexpected.chmod(0o600)
        with patch.object(manage, 'save_recovery', side_effect=inject), self.assertRaises((ValueError, OSError)):
            manage.prune_backups(self.root)
        self.assertEqual(unexpected.read_bytes(), b'preserve this unexpected file')

    @unittest.skipUnless(hasattr(os, 'fork'), 'process-death checks require POSIX')
    def test_hard_process_death_reconciles_precutover_and_protects_cutover(self):
        for point in ('snapshot', 'snapshot-written', 'ready', 'intent', 'current', 'delete'):
            with self.subTest(point=point):
                for p in (self.root / 'backups').iterdir():
                    shutil.rmtree(p)
                self.running = dict(self.initial); self.save_current(self.initial)
                if point == 'delete':
                    for n in range(7):
                        self.fixture_backup(n, lifecycle=manage.retention_state(True, False, 'settled'))
                stage = self.stage()
                pid = os.fork()
                if pid == 0:
                    original_save = manage.save_recovery
                    original_write = manage.write_private
                    original_operation = self.operation
                    original_unlink = Path.unlink
                    def save(record):
                        original_save(record)
                        state = record['retention']
                        if ((point == 'ready' and state['snapshot_ready'] and not state['cutover'])
                                or (point == 'intent' and state['cutover'])):
                            os._exit(91)
                    def write(path, payload):
                        original_write(path, payload)
                        if point == 'current' and path == self.root / 'current.json':
                            os._exit(91)
                    def operation(code, image, kind, backup=None, cfg=None):
                        if point == 'snapshot' and kind == 'backup':
                            shutil.copyfile(self.live / data.NAMES[0], backup / data.NAMES[0])
                            (backup / data.NAMES[0]).chmod(0o600)
                            os._exit(91)
                        result = original_operation(code, image, kind, backup, cfg)
                        if point == 'snapshot-written' and kind == 'check':
                            os._exit(91)
                        return result
                    def unlink(path, *args, **kwargs):
                        result = original_unlink(path, *args, **kwargs)
                        if point == 'delete' and path.parent.parent == self.root / 'backups':
                            os._exit(91)
                        return result
                    try:
                        with patch.object(manage, 'save_recovery', side_effect=save), \
                                patch.object(manage, 'write_private', side_effect=write), \
                                patch.object(manage, 'data_operation', side_effect=operation), \
                                patch.object(Path, 'unlink', unlink):
                            manage.apply(self.root, stage)
                    except BaseException:
                        os._exit(92)
                    os._exit(93)
                _, status = os.waitpid(pid, 0)
                self.assertEqual(os.waitstatus_to_exitcode(status), 91)
                if point == 'current':
                    self.running = json.loads((self.root / 'current.json').read_text())
                if point in ('intent', 'current'):
                    backup = self.names()[0]
                    with self.assertRaisesRegex(ValueError, 'Unresolved cutover'):
                        manage.apply(self.root, self.stage())
                    self.assertEqual(self.names(), [backup])
                    manage.recover(self.root, backup)
                manage.apply(self.root, self.stage())
                self.assertTrue(self.names())
                self.assertLessEqual(len(self.names()), 5)


if __name__ == "__main__":
    unittest.main()
