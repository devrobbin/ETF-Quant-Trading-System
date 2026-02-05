# HEARTBEAT.md - 定期检查任务

## OpenClaw GitHub 更新监控

每天检查一次 OpenClaw GitHub 仓库是否有重大更新。

### 执行命令

```bash
/root/.openclaw/workspace/tools/check-openclaw-updates.sh
```

### 检查内容

- 查看最新 release 版本
- 对比上次记录的版本
- 如果有新版本，生成报告通知用户

### 手动执行

如果需要立即检查更新，可以直接运行：

```bash
bash /root/.openclaw/workspace/tools/check-openclaw-updates.sh
```

---

*此文件由 OpenClaw 助手维护*