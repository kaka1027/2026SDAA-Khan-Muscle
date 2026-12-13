# 户外健身活动与共享装备协同调度平台

## 运行

1. 在 Windows 10 或 11 64 位环境安装 Python 3.12 64 位。
2. 解压整个压缩包，在解压目录双击 `Start_Windows.cmd`。
3. 在 Edge 或 Chrome 打开 `http://127.0.0.1:8011`。首次启动会建库并生成演示数据。按 Ctrl+C 停止服务。

依赖已随包提供。也可在解压目录运行 `python start.py`。默认端口占用时，运行 `python start.py --port 8012`，并在浏览器打开对应端口。服务仅监听本机回环地址。

| 角色 | 邮箱 | 初始密码 |
| --- | --- | --- |
| 普通用户 | `member@outdoor.test` | `TrailDemo!2026` |
| 领队 | `leader@outdoor.test` | `TrailDemo!2026` |
| 管理员 | `admin@outdoor.test` | `TrailDemo!2026` |

可在不同浏览器配置文件中分别登录三个角色。演示账号和数据均为虚构。

## 数据与源码

- `data/outdoor.sqlite3` 保存本机业务数据。重启服务器后记录仍可查询。需要一套全新的演示数据时，可用 `python start.py --db fresh.sqlite3 --port 8012` 启动备用实例。
- `*_model.py`、`core.py` 和 `*.sql` 分别提供领域规则、事务和数据库结构。
- `templates/` 和 `static/` 提供网页界面，`app.py`、`auth.py` 和各业务蓝图处理浏览器请求。
- `vendor/` 保存启动依赖及各依赖的许可证。

使用范围为课程演示，部署和功能验证范围见随附 Lab 11 报告。
