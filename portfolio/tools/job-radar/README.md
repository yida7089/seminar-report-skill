# 每日金融岗位雷达

Windows 下用 Codex 整理近期岗位，将 Markdown 清单转换成离线 HTML。编辑 [prompt.md](prompt.md) 可换城市、到岗时间和岗位范围。提示词要求核对官网和投递入口，工具只整理公开岗位信息。

安装 Python 与 Codex CLI，确认 Codex 已登录。也可使用支持该入口的 Windows Codex 安装包。从本目录运行。

```powershell
python -m pip install -r requirements.txt
powershell -NoProfile -File .\run_daily.ps1
```

打开生成的 `latest.html`。同目录保留带时间戳的清单、运行日志和 `last-status.json`。需要定时运行时，把上述 PowerShell 命令和本目录的绝对脚本路径添加到 Windows 任务计划程序，选用能访问 Codex 登录状态的用户会话。
