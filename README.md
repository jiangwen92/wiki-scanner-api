# PetPals Wiki Scanner

飞书知识库递归扫描服务，供 Anycross 工作流调用。

## 接口

### POST /list_all_docs

递归遍历指定飞书知识库空间，返回所有 docx 文档的扁平列表。

**请求体：**
```json
{
  "token": "飞书 tenant_access_token",
  "space_id": "知识库空间 ID"
}
```

**返回：**
```json
{
  "docs": [
    {
      "obj_token": "文档 token",
      "title": "文档标题",
      "breadcrumb": "目录路径 > 文档标题",
      "creator": "创建者 open_id",
      "depth": 2
    }
  ],
  "total": 42
}
```

### GET /health

健康检查。

## 部署到 Render.com

1. 推送到 GitHub 仓库
2. 登录 Render.com → New → Web Service
3. 连接 GitHub 仓库
4. Environment: Python 3, Instance Type: Free
5. Build Command: `pip install -r requirements.txt`
6. Start Command: 自动读取 Procfile
