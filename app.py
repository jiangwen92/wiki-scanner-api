from flask import Flask, request, jsonify
import requests

app = Flask(__name__)


def get_all_docs(token, space_id, parent_token=None, parent_title="", depth=0):
    """递归遍历飞书知识库，返回所有 docx 类型文档的扁平列表"""
    docs = []
    url = f"https://open.feishu.cn/open-apis/wiki/v2/spaces/{space_id}/nodes"
    params = {"page_size": 50}
    if parent_token:
        params["parent_node_token"] = parent_token

    headers = {"Authorization": f"Bearer {token}"}
    page_token = None

    while True:
        if page_token:
            params["page_token"] = page_token

        resp = requests.get(url, headers=headers, params=params).json()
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
                })

            if node.get("has_child"):
                children = get_all_docs(
                    token,
                    space_id,
                    parent_token=node["node_token"],
                    parent_title=breadcrumb,
                    depth=depth + 1,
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

    if not token or not space_id:
        return jsonify({"error": "missing token or space_id"}), 400

    docs = get_all_docs(token, space_id)
    return jsonify({"docs": docs, "total": len(docs)})


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)
