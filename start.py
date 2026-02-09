#!/usr/bin/env python3
"""
一键启动器 — 启动本地服务器 & 打开俄罗斯方块游戏
用法: python start.py
"""
import http.server
import os
import sys
import webbrowser
import threading
import socket

PORT = 8080

def find_free_port(start=8080):
    """找到一个可用端口"""
    for port in range(start, start + 100):
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.bind(('', port))
                return port
        except OSError:
            continue
    return start

def main():
    # 切换到 output 目录
    output_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'output')
    if not os.path.isdir(output_dir):
        print(f"[错误] 找不到 output 目录: {output_dir}")
        sys.exit(1)
    os.chdir(output_dir)

    port = find_free_port(PORT)
    url = f"http://localhost:{port}"

    handler = http.server.SimpleHTTPRequestHandler
    handler.extensions_map.update({'.js': 'application/javascript'})
    server = http.server.HTTPServer(('', port), handler)

    print("=" * 50)
    print("  经典俄罗斯方块 — 一键启动器")
    print("=" * 50)
    print(f"  游戏地址: {url}")
    print(f"  按 Ctrl+C 停止服务器")
    print("=" * 50)

    # 延迟打开浏览器
    threading.Timer(0.5, lambda: webbrowser.open(url)).start()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n  服务器已停止，再见！")
        server.shutdown()

if __name__ == "__main__":
    main()
