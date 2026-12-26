# SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""中文配音工作流 HTTP 示例。默认仅预览；--submit 才生成。"""
import argparse
import json
from pathlib import Path, PurePosixPath
import time
from urllib.error import HTTPError
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen
import uuid

ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = {"design": "01_声音设计_API.json", "clone": "02_声音克隆_API.json", "direction": "03_声音导演_API.json"}


def request_json(server, route, payload=None):
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    req = Request(server + route, data=data, headers={"Content-Type": "application/json"})
    try:
        with urlopen(req, timeout=30) as response:
            return json.load(response)
    except HTTPError as exc:
        raise RuntimeError(f"HTTP {exc.code}: {exc.read().decode('utf-8', errors='replace')}") from exc


def build_graph(args):
    graph = json.loads((ROOT / "api" / TEMPLATES[args.mode]).read_text(encoding="utf-8"))
    graph["2"]["inputs"]["text"] = args.text
    graph["2"]["inputs"]["seed"] = args.seed
    graph["1"]["inputs"]["download_if_missing"] = args.allow_download
    if args.mode in ("design", "direction"):
        if not args.instruction or not args.instruction.strip():
            raise ValueError("设计／导演模式需要 --instruction。")
        graph["2"]["inputs"]["instruction"] = args.instruction
    if args.mode != "design":
        name = args.reference_name
        if not name or "\\" in name or ":" in name or PurePosixPath(name).is_absolute() or ".." in PurePosixPath(name).parts:
            raise ValueError("--reference-name 必须是服务器 input 内的相对文件名。")
        graph["4"]["inputs"]["audio"] = name
        graph["5"]["inputs"]["download_if_missing"] = args.allow_download
        if args.reference_text is not None:
            if not args.reference_text.strip():
                raise ValueError("参考原文不能是空字符串。")
            graph["2"]["inputs"]["reference_audio"] = ["4", 0]
            graph["2"]["inputs"]["reference_text"] = args.reference_text
            del graph["5"]
    return graph


def submit_and_wait(server, graph, timeout):
    nodes = request_json(server, "/object_info")
    missing = sorted({node["class_type"] for node in graph.values()} - set(nodes))
    if missing:
        raise RuntimeError("ComfyUI 缺少节点：" + ", ".join(missing))
    result = request_json(server, "/prompt", {"prompt": graph, "client_id": str(uuid.uuid4())})
    if result.get("node_errors") or not result.get("prompt_id"):
        raise RuntimeError(json.dumps(result, ensure_ascii=False))
    prompt_id = result["prompt_id"]
    print("已提交 prompt_id:", prompt_id, flush=True)
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        entry = request_json(server, "/history/" + prompt_id).get(prompt_id)
        if entry:
            status = entry.get("status", {})
            if status.get("status_str") == "error":
                raise RuntimeError(json.dumps(status, ensure_ascii=False))
            if status.get("completed"):
                audio = [item for output in entry.get("outputs", {}).values() for item in output.get("audio", [])]
                if not audio:
                    raise RuntimeError("任务完成但没有 SaveAudio 输出，请检查历史记录。")
                target = ROOT / "generated" / prompt_id
                target.mkdir(parents=True, exist_ok=True)
                for index, item in enumerate(audio):
                    query = urlencode({key: item[key] for key in ("filename", "subfolder", "type")})
                    filename = Path(item["filename"].replace("\\", "/")).name
                    path = target / f"{index:02d}_{filename}"
                    with urlopen(server + "/view?" + query, timeout=60) as response:
                        with path.open("xb") as out:
                            out.write(response.read())
                    print("已保存:", path)
                return
        time.sleep(2)
    raise TimeoutError(f"等待超时；任务未取消，勿重复提交。继续查询 /history/{prompt_id}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=TEMPLATES, default="design")
    parser.add_argument("--text", required=True)
    parser.add_argument("--instruction")
    parser.add_argument("--reference-name")
    parser.add_argument("--reference-text")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--server", default="http://127.0.0.1:8188")
    parser.add_argument("--timeout", type=int, default=600)
    parser.add_argument("--allow-download", action="store_true")
    parser.add_argument("--submit", action="store_true")
    args = parser.parse_args()
    if not args.text.strip() or not 0 <= args.seed <= 2**31 - 1 or args.timeout <= 0:
        parser.error("台词不能为空；seed 范围为 0..2147483647；timeout 必须大于 0。")
    server = args.server.rstrip("/")
    url = urlsplit(server)
    if url.scheme not in ("http", "https") or not url.netloc or url.query or url.fragment:
        parser.error("--server 必须是有效的 HTTP(S) 服务地址。")
    graph = build_graph(args)
    if not args.submit:
        print(json.dumps({"mode": args.mode, "submitted": False, "prompt": graph}, ensure_ascii=False, indent=2))
        return
    submit_and_wait(server, graph, args.timeout)


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, ValueError, OSError, TimeoutError) as error:
        raise SystemExit(str(error))
