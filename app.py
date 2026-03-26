from flask import Flask, request, jsonify
import requests
import time

app = Flask(__name__)

MAX_TIME_SECONDS = 55


def get_all_docs(token, space_id, parent_token=None, parent_title="",
                 depth=0, max_depth=10, start_time=None):
    """递归遍历飞书知识库，返回所有 docx 类型文档的扁平列表"""
    if start_time and (time.time() - start_time) > MAX_TIME_SECONDS:
        return []

    if depth > max_depth:
        return []

    docs = []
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
            r = requests.get(url, headers=headers, params=params, timeout=10)
            resp = r.json()
        except Exception as e:
            app.logger.error(f"Feishu API error: {e}")
            break

        if resp.get("code", 0) != 0:
            app.logger.error(f"Feishu API returned code={resp.get('code')}, "
                             f"msg={resp.get('msg')}")
            break

        items = resp.get("data", {}).get("items", [])

        for node in items:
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
                children = get_all_docs(
                    token, space_id,
                    parent_token=node["node_token"],
                    parent_title=breadcrumb,
                    depth=depth + 1,
                    max_depth=max_depth,
                    start_time=start_time,
                )
                docs.extend(children)

        if not resp.get("data", {}).get("has_more"):
            break
        page_token = resp["data"].get("page_token")

    return docs


@app.route("/list_all_docs", methods=["POST"])
def list_all_docs():
    data = request.json or {}
    token = data.get("token", "")
    space_id = data.get("space_id", "")
    max_depth = data.get("max_depth", 10)

    if not token or not space_id:
        return jsonify({"error": "missing token or space_id"}), 400

    t0 = time.time()
    docs = get_all_docs(token, space_id, max_depth=max_depth, start_time=t0)
    elapsed = round(time.time() - t0, 2)
    truncated = elapsed > MAX_TIME_SECONDS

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
