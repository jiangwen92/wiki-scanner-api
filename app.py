from flask import Flask, request, jsonify
import requests
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

app = Flask(__name__)

MAX_TIME_SECONDS = 25


def fetch_children(token, space_id, parent_token, parent_title, depth, max_depth, start_time):
    """获取某个节点下的所有子节点（含分页），返回 (docs, child_tasks)"""
    if depth > max_depth:
        return [], []
    if start_time and (time.time() - start_time) > MAX_TIME_SECONDS:
        return [], []

    docs = []
    child_tasks = []
    url = f"https://open.feishu.cn/open-apis/wiki/v2/spaces/{space_id}/nodes"
    params = {"page_size": 50}
    if parent_token:
        params["parent_node_token"] = parent_token
    headers = {"Authorization": f"Bearer {token}"}
    page_token = None

    while True:
        if start_time and (time.time() - start_time) > MAX_TIME_SECONDS:
            break
        if page_token:
            params["page_token"] = page_token
        try:
            r = requests.get(url, headers=headers, params=params, timeout=8)
            resp = r.json()
        except Exception as e:
            app.logger.error(f"Feishu API error: {e}")
            break
        if resp.get("code", 0) != 0:
            app.logger.error(f"Feishu API code={resp.get('code')}, msg={resp.get('msg')}")
            break

        for node in resp.get("data", {}).get("items", []):
            title = node.get("title", "")
            breadcrumb = f"{parent_title} > {title}" if parent_title else title
            if node.get("obj_type") == "docx":
                docs.append({
                    "obj_token": node["obj_token"],
                    "title": title,
                    "breadcrumb": breadcrumb,
                    "creator": node.get("node_creator", ""),
                    "depth": depth,
                    "edit_time": node.get("obj_edit_time", ""),
                })
            if node.get("has_child"):
                child_tasks.append((node["node_token"], breadcrumb, depth + 1))

        if not resp.get("data", {}).get("has_more"):
            break
        page_token = resp["data"].get("page_token")

    return docs, child_tasks


def get_all_docs_concurrent(token, space_id, max_depth=10):
    """BFS + 线程池并发遍历，同层子节点并行请求"""
    start_time = time.time()
    all_docs = []
    pending = [(None, "", 0)]

    with ThreadPoolExecutor(max_workers=6) as executor:
        while pending:
            if (time.time() - start_time) > MAX_TIME_SECONDS:
                break

            futures = {}
            for pt, title, dep in pending:
                f = executor.submit(fetch_children, token, space_id, pt, title, dep, max_depth, start_time)
                futures[f] = (pt, title, dep)

            pending = []
            for f in as_completed(futures):
                try:
                    docs, child_tasks = f.result()
                    all_docs.extend(docs)
                    pending.extend(child_tasks)
                except Exception as e:
                    app.logger.error(f"Thread error: {e}")

    return all_docs, (time.time() - start_time) > MAX_TIME_SECONDS


@app.route("/list_all_docs", methods=["POST"])
def list_all_docs():
    data = request.json or {}
    token = data.get("token", "")
    space_id = data.get("space_id", "")
    max_depth = data.get("max_depth", 10)

    if not token or not space_id:
        return jsonify({"error": "missing token or space_id"}), 400

    t0 = time.time()
    docs, truncated = get_all_docs_concurrent(token, space_id, max_depth=max_depth)
    elapsed = round(time.time() - t0, 2)

    return jsonify({
        "docs": docs,
        "total": len(docs),
        "elapsed_seconds": elapsed,
        "truncated": truncated,
    })


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)
