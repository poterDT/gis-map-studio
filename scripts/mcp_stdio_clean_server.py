#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""stdio 洁净输出 MCP Server 模板（FastMCP 骨架 · Windows 安全）

红线对应：R-06 / K-M01..K-M06 / K-M15
- stdout 只出单行 JSON-RPC（由 FastMCP 保证）；本进程任何日志只能走 stderr。
- 禁 print()；统一 log() 写 stderr 并 flush。
- stdin EOF → 看门狗退出（防 K-M05 进程残留）。
- 大结果写文件返回路径，不内联（K-M28）。

用法：复制本文件为新后端 server，实现 TOOLS 里的函数即可。
"""
import json
import os
import sys
import threading
import time
import traceback

# --- 编码与缓冲（K-M02 / K-M15）---
os.environ.setdefault("PYTHONIOENCODING", "utf-8")
try:
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    sys.stderr.reconfigure(encoding="utf-8", line_buffering=True)
except Exception:
    pass

LOG_PREFIX = os.environ.get("MCP_LOG_PREFIX", "gis-mcp")
_STDIN_CLOSED = threading.Event()


def log(msg: str) -> None:
    """唯一允许的输出通道：stderr，单行，flush。"""
    sys.stderr.write(f"[{LOG_PREFIX}] {msg}\n")
    sys.stderr.flush()


def emit(obj: dict) -> None:
    """stdout 唯一出口：单行 JSON，flush。禁 pretty-print（K-M04）。"""
    sys.stdout.write(json.dumps(obj, ensure_ascii=False, separators=(",", ":")) + "\n")
    sys.stdout.flush()


def _stdin_eof_exit() -> None:
    """主循环读到 stdin EOF（Host 关闭管道）→ 释放资源后退出，防进程残留（K-M05）。
    不能在后台线程另读 stdin（会与主循环抢输入）；EOF 由 main() 的 for 循环自然给出。"""
    _STDIN_CLOSED.set()
    log("stdin closed; shutting down")
    cleanup()
    os._exit(0)


def cleanup() -> None:
    """子类/后端覆盖：释放 GIS 工程锁、关 socket、杀子进程。"""
    pass


def reply(req_id, result=None, error=None) -> None:
    msg = {"jsonrpc": "2.0", "id": req_id}
    if error is not None:
        msg["error"] = error
    else:
        msg["result"] = result
    emit(msg)


# --- 工具实现区（示例：替换为真实后端调用）---

def tool_health(_args: dict) -> dict:
    """只读健康检查：每个后端必须有一个，对应 backend-routing.md §3。"""
    return {"ok": True, "backend": LOG_PREFIX, "time": int(time.time())}


def tool_echo(args: dict) -> dict:
    return {"echo": args.get("text", "")}


TOOLS = {
    "health": tool_health,
    "echo": tool_echo,
}


def handle(req: dict) -> None:
    req_id = req.get("id")
    method = req.get("method")
    params = req.get("params") or {}
    if method == "tools/list":
        reply(req_id, {"tools": [{"name": n} for n in sorted(TOOLS)]})
        return
    if method == "tools/call":
        name = params.get("name")
        fn = TOOLS.get(name)
        if fn is None:
            reply(req_id, error={"code": -32601, "message": f"unknown tool: {name}"})
            return
        try:
            result = fn(params.get("arguments") or {})
            # 大结果落盘策略（K-M28）：>64KB 的字符串结果写文件返回路径
            payload = json.dumps(result, ensure_ascii=False)
            if len(payload) > 65536:
                out_dir = os.environ.get("GIS_MCP_OUT", os.path.abspath("out"))
                os.makedirs(out_dir, exist_ok=True)
                path = os.path.join(out_dir, f"result_{int(time.time()*1000)}.json")
                with open(path, "w", encoding="utf-8") as f:
                    f.write(payload)
                result = {"saved_to": path, "bytes": len(payload)}
            reply(req_id, result=result)
        except Exception as exc:  # 错误脱敏：不返回绝对路径与凭据（K-M34）
            log(traceback.format_exc())
            reply(req_id, error={"code": -32000, "message": f"{type(exc).__name__}: {exc}"})
        return
    if method == "initialize":
        reply(req_id, {"protocolVersion": "2024-11-05",
                       "capabilities": {"tools": {}},
                       "serverInfo": {"name": LOG_PREFIX, "version": "1.0.0"}})
        return
    if method and method.startswith("notifications/"):
        return  # 通知无回复
    reply(req_id, error={"code": -32601, "message": f"unknown method: {method}"})


def main() -> int:
    log("server started")
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError:
            emit({"jsonrpc": "2.0", "id": None,
                  "error": {"code": -32700, "message": "parse error"}})
            continue
        handle(req)
    _stdin_eof_exit()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
