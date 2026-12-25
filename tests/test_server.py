"""用假的 E3 測 server.py，不碰真的 E3。跑：python3 tests/test_server.py"""
import http.client
import json
import os
import re
import stat
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

SERVER = Path(__file__).resolve().parents[1] / "plugins/nycu-e3/server.py"
NOW, CALLS, BODY = int(time.time()), [], {"text": b"hello"}


class Fake(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_POST(self):
        q = dict(urllib.parse.parse_qsl(self.rfile.read(int(self.headers["Content-Length"])).decode()))
        fn, base = q.get("wsfunction"), f"http://127.0.0.1:{self.server.server_port}"
        CALLS.append(fn)
        if self.path == "/login/token.php":
            good = q == {"username": "s1", "password": "p&w<密", "service": "moodle_mobile_app"}
            return self.reply({"token": "good"} if good else {"error": "登入<b>無效</b>&lt;img&gt;"})
        if "pluginfile" in self.path:
            out = BODY["text"]
        elif q.get("wstoken") != "good":
            out = {"errorcode": "invalidtoken"}
        else:
            f = {"type": "file", "filename": "../../壞 路徑.pdf", "filesize": 5, "timemodified": NOW, "fileurl": base + "/pluginfile.php/1/a.pdf?x=1"}
            g = dict(f, filename="b.pdf", fileurl="https://evil.example/pluginfile.php/b.pdf")
            out = {
                "core_webservice_get_site_info": {"userid": 7},
                "core_enrol_get_users_courses": [
                    {"id": 1, "fullname": "1151.515001.統計學", "shortname": "1151.515001", "startdate": 1, "enddate": NOW + 9999},
                    {"id": 2, "fullname": "1141.515002.舊課", "shortname": "1141.515002", "startdate": 1, "enddate": 2}],
                "core_calendar_get_action_events_by_timesort": {"events": [
                    {"timesort": NOW + 86400, "activityname": "HW<b>5</b>", "course": {"fullname": "1151.515001.統計學"}, "url": base},
                    {"timesort": NOW - 86400, "activityname": "晚了", "course": {"fullname": "統計學"}}]},
                "mod_forum_get_forums_by_courses": [{"id": 9, "type": "news", "course": 1}, {"id": 8, "type": "general", "course": 1}],
                "mod_forum_get_forum_discussions": {"discussions": [{"created": NOW, "subject": "停課", "message": "<p>下週&amp;停課</p>"}]},
                "core_course_get_contents": [{"name": "第一週", "modules": [
                    {"modname": "resource", "name": "講義", "contents": [f, g]}, {"modname": "assign", "name": "x"}]}],
            }[fn]
        self.reply(out)

    def reply(self, out):
        out = out if isinstance(out, bytes) else json.dumps(out).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(out)))
        self.end_headers()
        self.wfile.write(out)


class T(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.http = ThreadingHTTPServer(("127.0.0.1", 0), Fake)
        threading.Thread(target=self.http.serve_forever, daemon=True).start()
        self.dir = Path(self.d.name)
        (self.dir / "token.key").write_text("good")
        env = dict(os.environ, E3_ORIGIN=f"http://127.0.0.1:{self.http.server_port}", E3_CONF=str(self.dir), E3_DOWNLOADS=str(self.dir / "dl"), E3_NO_BROWSER="1")
        self.p = subprocess.Popen([sys.executable, "-I", str(SERVER)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, env=env, text=True, encoding="utf-8")

    def tearDown(self):
        self.p.stdin.close()
        self.p.wait(5)
        self.p.stdout.close()
        self.http.shutdown()
        self.http.server_close()
        self.d.cleanup()

    def rpc(self, method, **params):
        self.p.stdin.write(json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}) + "\n")
        self.p.stdin.flush()
        return json.loads(self.p.stdout.readline())

    def tool(self, name, **args):
        r = self.rpc("tools/call", name=name, arguments=args)["result"]
        return r["content"][0]["text"], r.get("isError", False)

    def test_protocol(self):
        self.assertIn("tools", self.rpc("initialize", protocolVersion="2025-06-18")["result"]["capabilities"])
        self.p.stdin.write('{"jsonrpc":"2.0","method":"notifications/initialized"}\n壞掉的一行\n')
        self.assertEqual(len(self.rpc("tools/list")["result"]["tools"]), 7)
        self.assertEqual(self.rpc("nope")["error"]["code"], -32601)

    def test_read(self):
        due, _ = self.tool("e3_due")
        self.assertIn("HW5", due)
        self.assertIn("【已過期】", due)
        self.assertEqual(self.tool("e3_courses")[0], "- 1｜統計學")
        self.assertIn("舊課", self.tool("e3_courses", all_terms=True)[0])
        self.assertIn("下週&停課", self.tool("e3_announcements")[0])

    def test_download(self):
        name = "_.._壞 路徑.pdf"
        self.assertIn(name, self.tool("e3_materials", course_id=1)[0])
        for body in (b"hello", b"hello", b"HELLO"):
            BODY["text"] = body
            text, err = self.tool("e3_download", course_id=1, filename=name)
            self.assertFalse(err, text)
        BODY["text"] = b"hello"
        got = sorted(p.read_bytes() for p in (self.dir / "dl").rglob("*") if p.is_file())
        self.assertEqual(got, [b"HELLO", b"hello"])  # 同內容不重存，不同內容不蓋掉
        text, err = self.tool("e3_download", course_id=1, filename="b.pdf")
        self.assertTrue(err)  # 別的網站的網址：不送通行碼
        self.assertIn("不是 E3", text)

    def test_errors(self):
        self.assertTrue(self.tool("e3_materials", course_id="1")[1])
        self.assertTrue(self.tool("e3_due", days=9999)[1])
        self.assertTrue(self.tool("e3_due", x=1)[1])
        (self.dir / "token.key").write_text("bad")
        text, err = self.tool("e3_due")
        self.assertTrue(err)
        self.assertIn("e3_login", text)
        self.assertNotIn("bad", text)
        (self.dir / "token.key").unlink()
        self.assertIn("還沒登入", self.tool("e3_due")[0])

    def web(self, url, method="GET", form=None, **headers):
        host, path = re.match(r"http://([^/]+)(/.*)", url).groups()
        c = http.client.HTTPConnection(host, timeout=10)
        h = {"Origin": "http://" + host, "Content-Type": "application/x-www-form-urlencoded"} if form else {}
        c.request(method, path, urllib.parse.urlencode(form) if form else None, {**h, **headers})
        res = c.getresponse()
        out = res.status, res.read().decode(), res.headers
        c.close()
        return out

    def test_login_page(self):
        (self.dir / "token.key").unlink()
        text, err = self.tool("e3_login")
        self.assertFalse(err)
        url = re.search(r"http://127\.0\.0\.1:\S+", text)[0]
        code, page, head = self.web(url)
        self.assertEqual(code, 200)
        self.assertIn("非官方", page)
        self.assertIn("no-store", head["Cache-Control"])
        self.assertIn("form-action 'self'", head["Content-Security-Policy"])
        good, n = {"u": " s1 ", "p": "p&w<密"}, len(CALLS)
        # 別的網站、錯的主機名稱、猜網址、太大的內容：都不能送到 E3
        self.assertEqual(self.web(url, "POST", good, Origin="https://evil.example")[0], 404)
        self.assertEqual(self.web(url, "POST", good, Origin="null")[0], 404)
        self.assertEqual(self.web(url, Host="evil.example")[0], 404)
        self.assertEqual(self.web(url + "x", "POST", good)[0], 404)
        self.assertIn("欄位沒填", self.web(url, "POST", {"u": "s1", "p": "x" * 5000})[1])
        self.assertEqual(len(CALLS), n)
        code, page, _ = self.web(url, "POST", {"u": "s1", "p": "wrong-secret"})
        self.assertIn("登入失敗", page)
        self.assertNotIn("<img>", page)  # E3 回傳的字要跳脫
        self.assertNotIn("wrong-secret", page)
        self.assertFalse((self.dir / "token.key").exists())
        self.assertIn("登入成功", self.web(url, "POST", good)[1])
        self.assertEqual((self.dir / "token.key").read_text(), "good")
        self.assertEqual(stat.S_IMODE((self.dir / "token.key").stat().st_mode), 0o600)
        time.sleep(0.8)
        with self.assertRaises(OSError):  # 登入完網頁就關掉
            self.web(url)
        self.assertIn("HW5", self.tool("e3_due")[0])
        self.assertIn("已刪掉", self.tool("e3_logout")[0])
        self.assertEqual([p.name for p in self.dir.iterdir()], [])  # 沒有留下密碼或暫存檔

    def test_login_limit(self):
        url = re.search(r"http://127\.0\.0\.1:\S+", self.tool("e3_login")[0])[0]
        for _ in range(4):
            self.assertEqual(self.web(url, "POST", {"u": "a", "p": "b"})[0], 200)
        self.assertEqual(self.web(url, "POST", {"u": "a", "p": "b"})[0], 403)


if __name__ == "__main__":
    unittest.main()
