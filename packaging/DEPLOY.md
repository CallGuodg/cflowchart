# 部署 cflowchart Web UI

这个目录是一套自包含的部署包：一个 wheel（Python 包）+ Dockerfile + compose 文件。
界面完全离线（Mermaid 随包提供，不连 CDN），代码只在服务器本地解析，不写磁盘。

---

## 方式一：Docker（推荐，一条命令）

```bash
docker compose up -d --build
```

打开 http://<服务器地址>:8765/ 。

镜像基于 `python:3.12-slim`。构建时需要能访问 PyPI（拉 tree-sitter 的预编译 wheel），
内网环境请先配好 pip 镜像源，或在一台能联网的机器上构建好镜像再 `docker save` 拷进去。

不想用 compose：

```bash
docker build -t cflowchart:0.5.0 .
docker run -d --name cflowchart -p 8765:8765 --restart unless-stopped cflowchart:0.5.0
```

查看日志、停止：

```bash
docker logs -f cflowchart
docker compose down
```

---

## 方式二：直接 pip 安装（有 Python 3.9+ 的机器）

```bash
python -m pip install cflowchart-0.5.0-py3-none-any.whl
cflowchart serve --host 0.0.0.0 --port 8765 --no-browser
```

`--host 0.0.0.0` 才允许其他机器访问；默认只监听 127.0.0.1。

做成 systemd 服务（Linux）：

```ini
# /etc/systemd/system/cflowchart.service
[Unit]
Description=cflowchart web ui
After=network.target

[Service]
User=cflowchart
ExecStart=/usr/local/bin/cflowchart serve --host 0.0.0.0 --port 8765 --no-browser
Restart=on-failure
NoNewPrivileges=true
PrivateTmp=true

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl enable --now cflowchart
```

---

## 方式三：Windows 内网共享

在一台装了 Python 的 Windows 机器上：

```powershell
pip install cflowchart-0.5.0-py3-none-any.whl
cflowchart serve --host 0.0.0.0 -p 8765 --no-browser
```

同事访问 `http://<这台机器的IP>:8765/` 。

---

## 安全边界（请读一遍）

- **没有登录、没有鉴权**。谁能连上端口，谁就能用这个服务解析代码。
  它只做静态解析、不执行 C 代码，但只要不是完全可信的内网，
  就在前面加一层反向代理认证，或者不要用 `--host 0.0.0.0`。
- **不写磁盘**：解析结果只在内存和浏览器里，代码不落盘、不上传。
- **只有固定路由**：`/`、`/static/*`、`/vendor/mermaid.min.js`、`/api/*`，
  静态文件走白名单，不存在路径穿越。

Nginx 反代 + 基础认证示例：

```nginx
location / {
    auth_basic "cflowchart";
    auth_basic_user_file /etc/nginx/.htpasswd;
    proxy_pass http://127.0.0.1:8765;
    proxy_set_header Host $host;
}
```

---

## 反向代理下的注意事项

页面用相对路径请求 `/api/render`，所以放在子路径下（例如 `https://host/cflow/`）
需要 Nginx 同时改写路径，或者干脆给它一个独立域名/端口。最简单是独立端口。

---

## 不需要服务器的场景

只想把一张图发给别人看：生成单文件 HTML，双击就能打开，Mermaid 已内联：

```bash
cflowchart motor.c -f ctrl_loop -F html --inline-mermaid -o ctrl_loop.html
```

文件约 3.3 MB，无任何外部依赖，可以放进邮件、U 盘、内网 Wiki 附件。
